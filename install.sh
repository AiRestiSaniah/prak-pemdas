#!/usr/bin/env bash
# Jalankan di Raspberry Pi:  bash install.sh
set -e
cd "$(dirname "$0")"
sudo apt update && sudo apt install -y python3-venv python3-dev libgpiod2
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
sudo sed "s#/home/pi/smartclass#$(pwd)#g; s#User=pi#User=$USER#" smartclass.service > /tmp/smartclass.service
sudo mv /tmp/smartclass.service /etc/systemd/system/smartclass.service
sudo systemctl daemon-reload
sudo systemctl enable --now smartclass
echo "Selesai! Buka: http://$(hostname -I | awk '{print $1}'):5000"
