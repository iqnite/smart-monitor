echo "Smart Montitor Setup v1.0"
echo "Installing dependencies..."
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv ddcutil
echo "Cloning repository..."
git clone https://github.com/iqnite/smart-monitor.git
cd smart-monitor
echo "Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate
echo "Installing Python packages..."
pip install -r requirements.txt
echo "Configuring autostart..."
chmod +x scripts/smartmonitor.sh
sed -i "s|{PATH}|$(pwd)|g" scripts/smartmonitor.desktop
mkdir -p ~/.config/autostart
cp scripts/smartmonitor.desktop ~/.config/autostart/
chmod +x ~/.config/autostart/smartmonitor.desktop
echo "Preparing configuration files..."
mkdir -p ~/.config/smartmonitor
touch .env
echo "CONFIG_PATH=~/.config/smartmonitor/config.json" > .env
echo "Setup complete! Finish by configuring the application at ~/.config/smartmonitor/config.json"
