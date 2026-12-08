#!/bin/bash
set -euo pipefail
echo "Smart Montitor Setup v1.1"
echo "Installing dependencies..."
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv ddcutil
if [ "$EUID" -eq 0 ]; then
    echo "Running as root is not recommended. Continue? (y/n)"
    read -r answer
    if [ "$answer" != "y" ]; then
        exit 1
    fi
fi
if [ -d "smart-monitor" ]; then
    echo "Repository already exists. Updating..."
    cd smart-monitor || exit 1
    git fetch --all --prune --quiet
    git pull --ff-only --quiet
else
    echo "Cloning repository..."
    git clone https://github.com/iqnite/smart-monitor.git
    cd smart-monitor
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi
source .venv/bin/activate
echo "Installing Python packages..."
pip install -r requirements.txt
if [ ! -f "$HOME/.config/autostart/smartmonitor.desktop" ]; then
    echo "Configuring autostart..."
    chmod +x scripts/smartmonitor.sh
    mkdir -p "$HOME/.config/autostart"
    cp scripts/smartmonitor.desktop "$HOME/.config/autostart/smartmonitor.desktop"
    sed -i "s|{PATH}|$(pwd)|g" "$HOME/.config/autostart/smartmonitor.desktop"
    chmod +x "$HOME/.config/autostart/smartmonitor.desktop"
fi
if [ ! -f ".env" ]; then
    echo "Preparing configuration files..."
    mkdir -p "$HOME/.config/smartmonitor"
    echo "CONFIG_PATH=$HOME/.config/smartmonitor/config.json" > .env
fi
if ! command -v smartmonitor-update &> /dev/null; then
    echo "Adding update script to PATH..."
    sudo ln -s "$(pwd)/scripts/update.sh" /usr/local/bin/smartmonitor-update
    sudo sed -i "s|# {CDTOAPP}|cd $(pwd)|" /usr/local/bin/smartmonitor-update
    chmod +x scripts/update.sh
    chmod +x /usr/local/bin/smartmonitor-update
fi
echo "Setup complete! Finish by configuring the application at ~/.config/smartmonitor/config.json"
