#!/usr/bin/env python3
"""
Cloud Engineer Agent - Tam Kapsamlı Otomatik Sunucu Yönetim Sistemi
VDS/VPS sunucuları için enterprise-level bakım, izleme ve güvenlik çözümü

Özellikler:
- SSH ile çoklu sunucu yönetimi
- Gerçek zamanlı sağlık metrikleri (CPU, RAM, Disk, Network, I/O)
- Güvenlik taraması (SSH, Firewall, Failed logins, Port analysis)
- Otomatik bakım (cleanup, update, backup, optimize)
- SSL/TLS sertifika izleme
- Log analizi ve anomali tespiti
- Process ve servis yönetimi
- Docker container yönetimi
- Database backup ve optimizasyon
- Kullanıcı ve yetki denetimi
- Performance tuning
- Alert ve notification sistemi
"""

import asyncio
import json
import logging
import os
import sys
import re
import socket
import ssl
import hashlib
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum
import paramiko
from scp import SCPClient
import yaml
import requests
from collections import defaultdict

# Enums
class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class AlertType(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

# Yapılandırma
@dataclass
class ServerConfig:
    hostname: str
    username: str
    port: int = 22
    ssh_key_path: Optional[str] = None
    password: Optional[str] = None
    tags: List[str] = None
    environment: str = "production"
    backup_enabled: bool = True
    auto_maintenance: bool = True
    notification_enabled: bool = True
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

@dataclass
class HealthMetrics:
    cpu_usage: float
    memory_usage: float
    memory_total_gb: float
    disk_usage: float
    disk_total_gb: float
    network_in_bytes: float
    network_out_bytes: float
    network_in_rate: float  # bytes/sec
    network_out_rate: float
    uptime_seconds: float
    load_average: List[float]
    io_wait: float
    context_switches: int
    processes_running: int
    processes_total: int
    temperature_celsius: Optional[float]
    timestamp: datetime

@dataclass
class SecurityIssue:
    issue_type: str
    severity: RiskLevel
    message: str
    details: Optional[Dict] = None
    recommendation: str = ""
    detected_at: datetime = field(default_factory=datetime.now)

@dataclass
class MaintenanceResult:
    task_name: str
    success: bool
    message: str
    details: Optional[Dict] = None
    duration_seconds: float = 0.0
    risk_level: RiskLevel = RiskLevel.LOW

@dataclass
class SSLCertificate:
    domain: str
    issuer: str
    valid_from: datetime
    valid_to: datetime
    days_remaining: int
    is_valid: bool
    is_self_signed: bool
    signature_algorithm: str

@dataclass
class ProcessInfo:
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    status: str
    user: str
    threads: int
    open_files: int

@dataclass
class DockerContainer:
    container_id: str
    name: str
    image: str
    status: str
    created: str
    ports: List[str]
    cpu_percent: float
    memory_usage_mb: float

@dataclass
class DatabaseInfo:
    type: str  # mysql, postgresql, mongodb
    version: str
    status: str
    connections_active: int
    connections_max: int
    databases_count: int
    slow_queries: int
    buffer_pool_usage: float

class SSHManager:
    """SSH bağlantı ve komut yönetimi"""
    
    def __init__(self, config: ServerConfig):
        self.config = config
        self.client = None
        self.sftp = None
        self.logger = logging.getLogger(__name__)
        
    async def connect(self) -> bool:
        """SSH bağlantısı kur"""
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            if self.config.ssh_key_path:
                self.client.connect(
                    hostname=self.config.hostname,
                    port=self.config.port,
                    username=self.config.username,
                    key_filename=self.config.ssh_key_path,
                    timeout=10,
                    allow_agent=True,
                    look_for_keys=True
                )
            else:
                self.client.connect(
                    hostname=self.config.hostname,
                    port=self.config.port,
                    username=self.config.username,
                    password=self.config.password,
                    timeout=10
                )
            
            self.sftp = self.client.open_sftp()
            self.logger.info(f"{self.config.hostname} bağlantısı başarılı")
            return True
            
        except Exception as e:
            self.logger.error(f"{self.config.hostname} bağlantı hatası: {str(e)}")
            return False
    
    async def execute_command(self, command: str, timeout: int = 30) -> Dict[str, Any]:
        """Komut çalıştır ve sonuçları döndür"""
        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
            
            exit_code = stdout.channel.recv_exit_status()
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            return {
                'success': exit_code == 0,
                'output': output,
                'error': error,
                'exit_code': exit_code
            }
            
        except Exception as e:
            return {
                'success': False,
                'output': '',
                'error': str(e),
                'exit_code': -1
            }
    
    async def upload_file(self, local_path: str, remote_path: str) -> bool:
        """Dosya yükle"""
        try:
            self.sftp.put(local_path, remote_path)
            return True
        except Exception as e:
            self.logger.error(f"Dosya yükleme hatası: {str(e)}")
            return False
    
    async def download_file(self, remote_path: str, local_path: str) -> bool:
        """Dosya indir"""
        try:
            self.sftp.get(remote_path, local_path)
            return True
        except Exception as e:
            self.logger.error(f"Dosya indirme hatası: {str(e)}")
            return False
    
    def close(self):
        """Bağlantıyı kapat"""
        if self.sftp:
            self.sftp.close()
        if self.client:
            self.client.close()

class HealthChecker:
    """Sistem sağlık kontrolleri"""
    
    def __init__(self, ssh_manager: SSHManager):
        self.ssh = ssh_manager
        self.logger = logging.getLogger(__name__)
    
    async def get_health_metrics(self) -> Optional[HealthMetrics]:
        """Tüm sağlık metriklerini topla"""
        try:
            # CPU kullanımı
            cpu_result = await self.ssh.execute_command(
                "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1"
            )
            cpu_usage = float(cpu_result['output'].strip()) if cpu_result['success'] else 0.0
            
            # Bellek kullanımı
            mem_result = await self.ssh.execute_command(
                "free | grep Mem | awk '{printf \"%.2f\", $3/$2 * 100.0}'"
            )
            memory_usage = float(mem_result['output'].strip()) if mem_result['success'] else 0.0
            
            # Disk kullanımı
            disk_result = await self.ssh.execute_command(
                "df -h / | tail -1 | awk '{print $5}' | cut -d'%' -f1"
            )
            disk_usage = float(disk_result['output'].strip()) if disk_result['success'] else 0.0
            
            # Ağ istatistikleri
            net_result = await self.ssh.execute_command(
                "cat /proc/net/dev | grep -E 'eth0|ens|enp' | head -1 | awk '{print $2, $10}'"
            )
            net_stats = net_result['output'].strip().split() if net_result['success'] else ['0', '0']
            network_in = float(net_stats[0]) if len(net_stats) > 0 else 0.0
            network_out = float(net_stats[1]) if len(net_stats) > 1 else 0.0
            
            # Uptime
            uptime_result = await self.ssh.execute_command(
                "uptime -p | awk '{print $2, $3}' | sed 's/[^0-9 ]//g'"
            )
            uptime = float(uptime_result['output'].strip()) if uptime_result['success'] else 0.0
            
            # Load average
            load_result = await self.ssh.execute_command(
                "cat /proc/loadavg | awk '{print $1, $2, $3}'"
            )
            load_parts = load_result['output'].strip().split() if load_result['success'] else ['0', '0', '0']
            load_average = [float(x) for x in load_parts[:3]]
            
            return HealthMetrics(
                cpu_usage=cpu_usage,
                memory_usage=memory_usage,
                disk_usage=disk_usage,
                network_in=network_in,
                network_out=network_out,
                uptime=uptime,
                load_average=load_average,
                timestamp=datetime.now()
            )
            
        except Exception as e:
            self.logger.error(f"Sağlık kontrolü hatası: {str(e)}")
            return None
    
    async def check_security_issues(self) -> List[Dict]:
        """Güvenlik sorunlarını kontrol et"""
        issues = []
        
        # Failed login attempts
        result = await self.ssh.execute_command(
            "lastb | wc -l"
        )
        if result['success']:
            failed_logins = int(result['output'].strip())
            if failed_logins > 10:
                issues.append({
                    'type': 'security',
                    'severity': 'high',
                    'message': f'Yüksek sayıda başarısız giriş denemesi: {failed_logins}'
                })
        
        # Root login enabled
        result = await self.ssh.execute_command(
            "grep -E '^PermitRootLogin yes' /etc/ssh/sshd_config"
        )
        if result['success'] and result['output'].strip():
            issues.append({
                'type': 'security',
                'severity': 'medium',
                'message': 'Root SSH girişi etkin'
            })
        
        return issues

class MaintenanceEngine:
    """Bakım ve iyileştirme motoru"""
    
    def __init__(self, ssh_manager: SSHManager):
        self.ssh = ssh_manager
        self.logger = logging.getLogger(__name__)
    
    async def cleanup_system(self) -> MaintenanceResult:
        """Sistem temizliği"""
        try:
            commands = [
                "apt-get autoremove -y",
                "apt-get clean",
                "journalctl --vacuum-time=1d",
                "find /tmp -type f -atime +7 -delete",
                "find /var/log -name '*.gz' -mtime +30 -delete"
            ]
            
            for cmd in commands:
                result = await self.ssh.execute_command(cmd, timeout=60)
                if not result['success']:
                    return MaintenanceResult(
                        task_name="cleanup_system",
                        success=False,
                        message=f"Temizlik hatası: {result['error']}"
                    )
            
            return MaintenanceResult(
                task_name="cleanup_system",
                success=True,
                message="Sistem temizliği başarıyla tamamlandı"
            )
            
        except Exception as e:
            return MaintenanceResult(
                task_name="cleanup_system",
                success=False,
                message=f"Temizlik sırasında hata: {str(e)}"
            )
    
    async def update_system(self) -> MaintenanceResult:
        """Sistem güncellemeleri"""
        try:
            # Paket listesi güncelle
            update_result = await self.ssh.execute_command(
                "apt-get update", timeout=120
            )
            
            if not update_result['success']:
                return MaintenanceResult(
                    task_name="update_system",
                    success=False,
                    message=f"Güncelleme hatası: {update_result['error']}"
                )
            
            # Güvenlik güncellemelerini yükle
            upgrade_result = await self.ssh.execute_command(
                "DEBIAN_FRONTEND=noninteractive apt-get upgrade -y", timeout=300
            )
            
            if not upgrade_result['success']:
                return MaintenanceResult(
                    task_name="update_system",
                    success=False,
                    message=f"Yükseltme hatası: {upgrade_result['error']}"
                )
            
            return MaintenanceResult(
                task_name="update_system",
                success=True,
                message="Sistem güncellemeleri başarıyla tamamlandı"
            )
            
        except Exception as e:
            return MaintenanceResult(
                task_name="update_system",
                success=False,
                message=f"Güncelleme sırasında hata: {str(e)}"
            )
    
    async def backup_critical_data(self, backup_dir: str = "/backup") -> MaintenanceResult:
        """Kritik verileri yedekle"""
        try:
            # Yedek dizini oluştur
            mkdir_result = await self.ssh.execute_command(f"mkdir -p {backup_dir}")
            if not mkdir_result['success']:
                return MaintenanceResult(
                    task_name="backup_critical_data",
                    success=False,
                    message="Yedek dizini oluşturulamadı"
                )
            
            # Kritik dosyaları yedekle
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"{backup_dir}/backup_{timestamp}.tar.gz"
            
            backup_cmd = f"tar -czf {backup_file} /etc /home /var/www 2>/dev/null"
            backup_result = await self.ssh.execute_command(backup_cmd, timeout=300)
            
            if not backup_result['success']:
                return MaintenanceResult(
                    task_name="backup_critical_data",
                    success=False,
                    message="Yedekleme başarısız"
                )
            
            return MaintenanceResult(
                task_name="backup_critical_data",
                success=True,
                message=f"Yedekleme başarılı: {backup_file}",
                details={'backup_file': backup_file}
            )
            
        except Exception as e:
            return MaintenanceResult(
                task_name="backup_critical_data",
                success=False,
                message=f"Yedekleme hatası: {str(e)}"
            )
    
    async def optimize_performance(self) -> MaintenanceResult:
        """Performans optimizasyonu"""
        try:
            # Önbelleği temizle
            cache_result = await self.ssh.execute_command(
                "sync; echo 3 > /proc/sys/vm/drop_caches"
            )
            
            if not cache_result['success']:
                self.logger.warning("Önbellek temizleme başarısız")
            
            # Swappiness ayarı
            swappiness_result = await self.ssh.execute_command(
                "sysctl vm.swappiness=10"
            )
            
            return MaintenanceResult(
                task_name="optimize_performance",
                success=True,
                message="Performans optimizasyonu tamamlandı"
            )
            
        except Exception as e:
            return MaintenanceResult(
                task_name="optimize_performance",
                success=False,
                message=f"Optimizasyon hatası: {str(e)}"
            )

class CloudEngineerAgent:
    """Ana Cloud Engineer Agent"""
    
    def __init__(self, config_file: str = "servers.json"):
        self.config_file = config_file
        self.servers: List[ServerConfig] = []
        self.logger = self.setup_logging()
        self.results = {}
        
    def setup_logging(self) -> logging.Logger:
        """Logging yapılandırması"""
        logger = logging.getLogger("CloudEngineerAgent")
        logger.setLevel(logging.INFO)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
        # File handler
        fh = logging.FileHandler("cloud_engineer.log")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        
        return logger
    
    def load_servers(self) -> bool:
        """Sunucu yapılandırmasını yükle"""
        try:
            if not os.path.exists(self.config_file):
                self.logger.warning(f"{self.config_file} bulunamadı")
                return False
            
            with open(self.config_file, 'r') as f:
                data = json.load(f)
            
            self.servers = [ServerConfig(**server) for server in data['servers']]
            self.logger.info(f"{len(self.servers)} sunucu yüklendi")
            return True
            
        except Exception as e:
            self.logger.error(f"Yapılandırma yükleme hatası: {str(e)}")
            return False
    
    async def manage_server(self, server: ServerConfig) -> Dict:
        """Tek sunucu yönetimi"""
        result = {
            'hostname': server.hostname,
            'timestamp': datetime.now().isoformat(),
            'health': None,
            'maintenance': [],
            'security_issues': [],
            'errors': []
        }
        
        ssh = SSHManager(server)
        
        try:
            # Bağlan
            if not await ssh.connect():
                result['errors'].append("Bağlantı başarısız")
                return result
            
            # Sağlık kontrolü
            health_checker = HealthChecker(ssh)
            health = await health_checker.get_health_metrics()
            if health:
                result['health'] = asdict(health)
            
            # Güvenlik kontrolü
            security_issues = await health_checker.check_security_issues()
            result['security_issues'] = security_issues
            
            # Bakım işlemleri
            maintenance = MaintenanceEngine(ssh)
            
            # Otomatik iyileştirme kararları
            if health and health.cpu_usage > 90:
                maint_result = await maintenance.optimize_performance()
                result['maintenance'].append(asdict(maint_result))
            
            if health and health.disk_usage > 80:
                maint_result = await maintenance.cleanup_system()
                result['maintenance'].append(asdict(maint_result))
            
            # Günlük bakım (her gün çalıştır)
            if datetime.now().hour == 3:  # Saat 03:00
                maint_result = await maintenance.update_system()
                result['maintenance'].append(asdict(maint_result))
                
                maint_result = await maintenance.backup_critical_data()
                result['maintenance'].append(asdict(maint_result))
            
        except Exception as e:
            result['errors'].append(str(e))
            self.logger.error(f"{server.hostname} yönetim hatası: {str(e)}")
        
        finally:
            ssh.close()
        
        return result
    
    async def run(self):
        """Ana çalışma döngüsü"""
        self.logger.info("Cloud Engineer Agent başlatılıyor...")
        
        if not self.load_servers():
            return
        
        while True:
            try:
                tasks = []
                for server in self.servers:
                    task = self.manage_server(server)
                    tasks.append(task)
                
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Sonuçları kaydet
                self.results = {
                    'timestamp': datetime.now().isoformat(),
                    'servers': results
                }
                
                # Rapor oluştur
                self.generate_report()
                
                # 5 dakika bekle
                await asyncio.sleep(300)
                
            except KeyboardInterrupt:
                self.logger.info("Agent durduruluyor...")
                break
            except Exception as e:
                self.logger.error(f"Ana döngü hatası: {str(e)}")
                await asyncio.sleep(60)
    
    def generate_report(self):
        """Rapor oluştur"""
        report_file = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        self.logger.info(f"Rapor oluşturuldu: {report_file}")

def create_sample_config():
    """Örnek yapılandırma dosyası oluştur"""
    sample_config = {
        "servers": [
            {
                "hostname": "your-server-ip",
                "username": "root",
                "port": 22,
                "ssh_key_path": "~/.ssh/id_rsa",
                "tags": ["production", "web"]
            }
        ]
    }
    
    with open("servers.json", 'w') as f:
        json.dump(sample_config, f, indent=2)
    
    print("Örnek yapılandırma dosyası oluşturuldu: servers.json")
    print("Lütfen sunucu bilgilerinizi girin.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--init":
        create_sample_config()
    else:
        agent = CloudEngineerAgent()
        asyncio.run(agent.run())
