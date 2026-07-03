#!/bin/bash
set -e

if [ "$EUID" -ne 0 ]; then
  echo "Lütfen root yetkisiyle (sudo) çalıştırın."
  exit 1
fi

echo ">> Kaldırılıyor..."

systemctl stop server-care-agent.timer || true
systemctl disable server-care-agent.timer || true
systemctl stop server-care-agent.service || true
systemctl disable server-care-agent.service || true

rm -f /etc/systemd/system/server-care-agent.service
rm -f /etc/systemd/system/server-care-agent.timer

systemctl daemon-reload

rm -rf /opt/server-care-agent

echo ">> Başarıyla kaldırıldı."
