#!/bin/bash
set -e

if [ "$EUID" -ne 0 ]; then
  echo "Lütfen root yetkisiyle (sudo) çalıştırın."
  exit 1
fi

AGENT_SRC_DIR=$(pwd)
DIR="/opt/server-care-agent"
echo ">> Kurulum başlıyor: $DIR"

mkdir -p $DIR/logs $DIR/reports $DIR/scripts

# Python ve venv kontrol
apt-get update
apt-get install -y python3 python3-venv python3-pip

# Virtual Environment
python3 -m venv $DIR/venv
$DIR/venv/bin/pip install -r $AGENT_SRC_DIR/requirements.txt

cp $AGENT_SRC_DIR/agent.py $DIR/
cp -r $AGENT_SRC_DIR/scripts/* $DIR/scripts/

# Config yedeği kontrolü
if [ -f "$DIR/config.yaml" ]; then
    cp $DIR/config.yaml "$DIR/config.yaml.bak.$(date +%F_%T)"
    echo ">> Mevcut config.yaml yedeklendi."
else
    cp $AGENT_SRC_DIR/config.yaml $DIR/config.yaml
fi

# Dosya İzinleri (Güvenlik)
chown -R root:root $DIR
chmod 700 $DIR
chmod 600 $DIR/config.yaml
chmod +x $DIR/agent.py

# Systemd Entegrasyonu
cp $AGENT_SRC_DIR/systemd/server-care-agent.service /etc/systemd/system/
cp $AGENT_SRC_DIR/systemd/server-care-agent.timer /etc/systemd/system/

systemctl daemon-reload
echo ">> Servis ve Timer yüklendi."
echo ">> Aktifleştirmek için: systemctl enable --now server-care-agent.timer"
echo ">> Başarıyla kuruldu!"
