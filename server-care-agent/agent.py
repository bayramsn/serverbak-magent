#!/usr/bin/env python3
import os
import sys
import subprocess
import json
import yaml
import psutil
import logging
import argparse
import re
from datetime import datetime, timezone, timedelta
import requests

# Path Configurations
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
CONFIG_PATH = os.path.join(BASE_DIR, "config.yaml")

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

# Logging Setup
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "agent.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# Secret Redaction Patterns
SECRET_PATTERNS = [
    re.compile(r"(?i)(password|passwd|token|api_key|secret|private_key)\s*(=|:)\s*([^\s,]+)"),
    re.compile(r"(?i)(Authorization:\s*Bearer\s+)([a-zA-Z0-9_\-\.]+)"),
    re.compile(r"-----BEGIN PRIVATE KEY-----[\s\S]*?-----END PRIVATE KEY-----")
]

def redact_secrets(text: str) -> str:
    if not text:
        return text
    for pattern in SECRET_PATTERNS:
        if pattern.groups == 0:
            text = pattern.sub(r"***REDACTED***", text)
        else:
            try:
                text = pattern.sub(r"\g<1>***REDACTED***", text)
            except Exception:
                pass
    return text

class RiskLevel:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ConfigLoader:
    def __init__(self, path: str):
        if not os.path.exists(path):
            logging.error("Config file missing!")
            sys.exit(1)
        with open(path, 'r') as f:
            self.config = yaml.safe_load(f)

    def get(self, key_path: str, default=None):
        keys = key_path.split('.')
        val = self.config
        for k in keys:
            if isinstance(val, dict) and k in val:
                val = val[k]
            else:
                return default
        return val

class CommandRunner:
    def __init__(self, dry_run=False):
        self.dry_run = dry_run
        self.audit_file = os.path.join(LOG_DIR, "audit.jsonl")

    def run(self, cmd: list, risk: str = RiskLevel.LOW, timeout: int = 15) -> dict:
        result = {
            "time": datetime.now(timezone.utc).isoformat(),
            "command": " ".join(cmd),
            "risk": risk,
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": "",
            "duration_ms": 0,
            "dry_run": self.dry_run
        }

        # Sadece LOW işlemlere izin var dry_run modunda
        if self.dry_run and risk in [RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]:
            result["stdout"] = "SKIPPED (DRY RUN)"
            self._audit(result)
            return result

        start_time = datetime.now()
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            result["stdout"] = redact_secrets(proc.stdout.strip())
            result["stderr"] = redact_secrets(proc.stderr.strip())
            result["exit_code"] = proc.returncode
            result["success"] = (proc.returncode == 0)
        except subprocess.TimeoutExpired:
            result["stderr"] = "Command timed out."
        except Exception as e:
            result["stderr"] = f"Execution error: {str(e)}"

        result["duration_ms"] = int((datetime.now() - start_time).total_seconds() * 1000)
        self._audit(result)
        return result

    def _audit(self, data: dict):
        with open(self.audit_file, "a") as f:
            f.write(json.dumps(data) + "\n")

class ServerCareAgent:
    def __init__(self, args):
        self.args = args
        self.config = ConfigLoader(CONFIG_PATH)
        self.cmd = CommandRunner(dry_run=args.dry_run)
        self.report = {"warnings": [], "recommendations": [], "health": {}, "services": {}, "docker": {}, "updates": {}, "backups": {}, "security": {}, "score": 100}

    def check_system_health(self):
        try:
            cpu = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage('/').percent
            uptime = os.popen('uptime -p').read().strip()

            self.report["health"] = {
                "cpu_percent": cpu,
                "ram_percent": ram,
                "disk_percent": disk,
                "uptime": uptime
            }

            if disk > self.config.get("thresholds.disk_critical", 90):
                self.report["score"] -= 25
                self.report["warnings"].append(f"CRITICAL: Disk usage is {disk}%")
            elif disk > self.config.get("thresholds.disk_warning", 80):
                self.report["score"] -= 10
                self.report["warnings"].append(f"WARNING: Disk usage is {disk}%")
        except Exception as e:
            logging.error(f"System health check error: {e}")

    def check_services(self):
        services = self.config.get("services", {})
        for svc, conf in services.items():
            if not conf.get("enabled", False):
                continue

            res = self.cmd.run(["systemctl", "is-active", svc])
            is_active = res["success"]
            self.report["services"][svc] = "active" if is_active else "inactive"

            if not is_active:
                if conf.get("critical"):
                    self.report["score"] -= 25
                    self.report["warnings"].append(f"Service {svc} is DOWN!")

                if conf.get("auto_restart") and svc not in ["mysql", "postgresql", "mariadb"]:
                    if self.config.get("risk_policy.auto_fix_medium_risk", False):
                        restart_res = self.cmd.run(["systemctl", "restart", svc], risk=RiskLevel.MEDIUM)
                        if restart_res["success"]:
                            self.report["warnings"].append(f"Service {svc} restarted successfully.")
                            self.report["services"][svc] = "active"

    def check_web_server(self):
        if self.config.get("services.nginx.enabled", False):
            res = self.cmd.run(["nginx", "-t"])
            if not res["success"]:
                self.report["warnings"].append("Nginx config test failed.")
            else:
                self.cmd.run(["tail", "-n", "200", "/var/log/nginx/error.log"])
        if self.config.get("services.apache2.enabled", False):
            res = self.cmd.run(["apachectl", "configtest"])
            if not res["success"]:
                self.report["warnings"].append("Apache config test failed.")

    def check_database(self):
        if self.config.get("services.mysql.enabled", False) or self.config.get("services.mariadb.enabled", False):
            res = self.cmd.run(["mysqladmin", "ping"])
            if not res["success"]:
                self.report["warnings"].append("MySQL/MariaDB ping failed.")
        if self.config.get("services.postgresql.enabled", False):
            res = self.cmd.run(["pg_isready"])
            if not res["success"]:
                self.report["warnings"].append("PostgreSQL pg_isready failed.")

    def check_docker(self):
        if self.config.get("services.docker.enabled", False):
            res = self.cmd.run(["docker", "info"])
            if res["success"]:
                self.report["docker"]["installed"] = True
                self.report["docker"]["running"] = True
                ps_res = self.cmd.run(["docker", "ps", "-q"])
                running = len(ps_res["stdout"].splitlines()) if ps_res["stdout"] else 0
                ps_exited_res = self.cmd.run(["docker", "ps", "-q", "-f", "status=exited"])
                exited = len(ps_exited_res["stdout"].splitlines()) if ps_exited_res["stdout"] else 0
                self.report["docker"]["containers"] = {"running": running, "exited": exited}
                if exited > 0:
                    self.report["warnings"].append(f"Docker: {exited} exited containers.")
            else:
                self.report["docker"]["installed"] = False
                self.report["docker"]["running"] = False

    def check_updates(self):
        if self.config.get("updates.check_available_updates", False):
            self.cmd.run(["apt-get", "update"], timeout=120)
            res = self.cmd.run(["apt", "list", "--upgradable"])
            lines = res["stdout"].splitlines()
            total = max(0, len(lines) - 1)
            sec = sum(1 for line in lines if "security" in line.lower())
            kernel = any("linux-image" in line for line in lines)
            self.report["updates"] = {
                "total_available": total,
                "security_updates": sec,
                "kernel_related": kernel,
            }
            if kernel:
                self.report["score"] -= 10
                self.report["warnings"].append("Kernel update is pending.")
            if sec > 0:
                self.report["score"] -= 10
                self.report["warnings"].append(f"There are {sec} security updates pending.")

    def check_backups(self):
        if self.config.get("backups.enabled", False):
            max_age = self.config.get("backups.max_age_hours", 24)
            paths = self.config.get("backups.paths", [])
            latest_file = None
            latest_time = 0
            for path in paths:
                if os.path.exists(path):
                    for f in os.listdir(path):
                        fp = os.path.join(path, f)
                        if os.path.isfile(fp):
                            mtime = os.path.getmtime(fp)
                            if mtime > latest_time:
                                latest_time = mtime
                                latest_file = fp

            if latest_file:
                age_hours = (datetime.now().timestamp() - latest_time) / 3600
                self.report["backups"]["latest_backup"] = latest_file
                self.report["backups"]["age_hours"] = round(age_hours, 1)
                if age_hours > max_age:
                    self.report["score"] -= 20
                    self.report["warnings"].append(f"Backup is older than {max_age} hours!")
                    self.report["backups"]["status"] = "warning"
                else:
                    self.report["backups"]["status"] = "healthy"
            else:
                self.report["score"] -= 20
                self.report["warnings"].append("No backups found!")
                self.report["backups"]["status"] = "critical"

    def check_security(self):
        sec_config = self.config.get("security", {})

        if sec_config.get("check_ssh_root_login"):
            res = self.cmd.run(["grep", "^PermitRootLogin", "/etc/ssh/sshd_config"])
            if "yes" in res["stdout"]:
                self.report["score"] -= 20
                self.report["warnings"].append("SSH PermitRootLogin is enabled!")

        if sec_config.get("check_ufw_status"):
            res = self.cmd.run(["ufw", "status"])
            if not res["success"] or "inactive" in res["stdout"]:
                self.report["score"] -= 15
                self.report["warnings"].append("UFW is INACTIVE!")
                self.report["recommendations"].append("Enable UFW firewall.")

        if sec_config.get("check_failed_logins"):
            res = self.cmd.run(["journalctl", "-u", "ssh", "--since", "24 hours ago", "--grep", "Failed password"])
            count = res["stdout"].count("\n")
            if count > sec_config.get("suspicious_login_threshold", 10):
                self.report["score"] -= 10
                self.report["warnings"].append(f"{count} failed login attempts detected!")
                self.report["recommendations"].append("Check SSH logs and consider Fail2ban.")

        if sec_config.get("check_open_ports"):
            res = self.cmd.run(["ss", "-tulpen"])
            if "3306" in res["stdout"] and "*:3306" in res["stdout"] or "0.0.0.0:3306" in res["stdout"]:
                self.report["score"] -= 30
                self.report["warnings"].append("MySQL port 3306 is open to 0.0.0.0!")

        ssl_domains = self.config.get("ssl.domains", [])
        for domain in ssl_domains:
            # Fake SSL check for MVP
            pass

    def perform_maintenance(self):
        if self.config.get("maintenance.apt_clean"):
            self.cmd.run(["apt-get", "clean"], risk=RiskLevel.MEDIUM)

        vacuum_days = self.config.get("maintenance.journal_vacuum_days")
        if vacuum_days:
            self.cmd.run(["journalctl", f"--vacuum-time={vacuum_days}d"], risk=RiskLevel.MEDIUM)

    def generate_report(self):
        self.report["score"] = max(0, min(100, self.report["score"]))

        if self.report["score"] == 100:
            status = "HEALTHY"
        elif self.report["score"] >= 80:
            status = "GOOD"
        elif self.report["score"] >= 60:
            status = "WARNING"
        else:
            status = "CRITICAL"

        self.report["status"] = status

        if self.args.json:
            print(json.dumps(self.report, indent=4))
            return ""

        txt_report = f"🛠 Server Care Report ({status}) - Score: {self.report['score']}\n"
        txt_report += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        txt_report += f"CPU: {self.report['health'].get('cpu_percent')}% | RAM: {self.report['health'].get('ram_percent')}% | Disk: {self.report['health'].get('disk_percent')}%\n"
        txt_report += "\nServices:\n"
        for k, v in self.report["services"].items():
            txt_report += f" - {k}: {v}\n"
        if self.report["updates"].get("total_available") is not None:
            txt_report += f"\nUpdates: {self.report['updates']['total_available']} pending, {self.report['updates']['security_updates']} security.\n"
        txt_report += "\nWarnings:\n"
        for w in self.report["warnings"]:
            txt_report += f" [!] {w}\n"
        if self.report["recommendations"]:
            txt_report += "\nRecommendations:\n"
            for r in self.report["recommendations"]:
                txt_report += f" * {r}\n"

        with open(os.path.join(REPORT_DIR, "latest_report.txt"), "w") as f:
            f.write(txt_report)
        with open(os.path.join(REPORT_DIR, "latest_report.json"), "w") as f:
            json.dump(self.report, f, indent=4)

        return txt_report

    def send_notification(self, txt_report):
        if self.args.no_notify:
            return
        tele_conf = self.config.get("notifications.telegram", {})
        if tele_conf.get("enabled"):
            token = tele_conf.get("bot_token")
            chat_id = tele_conf.get("chat_id")
            if token and chat_id:
                url = f"https://api.telegram.org/bot{token}/sendMessage"
                try:
                    safe_msg = redact_secrets(txt_report[:4000])
                    requests.post(url, json={"chat_id": chat_id, "text": safe_msg}, timeout=10)
                except Exception as e:
                    logging.error(f"Telegram notification failed: {e}")

    def run(self):
        logging.info("Agent started.")
        sec = self.args.section
        if not sec or sec in ["system", "all"]:
            self.check_system_health()
        if not sec or sec in ["services", "all"]:
            self.check_services()
            self.check_web_server()
            self.check_database()
            self.check_docker()
        if not sec or sec in ["security", "all"]:
            self.check_security()
        if not sec or sec in ["updates", "all"]:
            self.check_updates()
        if not sec or sec in ["system", "all"]:
            self.check_backups()

        if not self.args.dry_run:
            self.perform_maintenance()

        report_txt = self.generate_report()
        if report_txt:
            print(report_txt)
        if not self.args.json and report_txt:
            self.send_notification(report_txt)
        logging.info("Agent finished.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Server Care Agent")
    parser.add_argument("--dry-run", action="store_true", help="Do not execute changes")
    parser.add_argument("--once", action="store_true", help="Run once (default behavior)")
    parser.add_argument("--no-notify", action="store_true", help="Do not send notifications")
    parser.add_argument("--section", choices=["security", "system", "services", "updates", "all"], default="all", help="Run specific section")
    parser.add_argument("--json", action="store_true", help="Output report in JSON format")
    args = parser.parse_args()

    agent = ServerCareAgent(args)
    agent.run()
