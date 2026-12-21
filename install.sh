#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Installing system dependencies..."
sudo apt update
sudo apt install -y python3-tk python3-venv libportaudio2

echo "Setting up Python virtual environment..."
python3 -m venv "$SCRIPT_DIR/venv"
"$SCRIPT_DIR/venv/bin/pip" install --upgrade pip
"$SCRIPT_DIR/venv/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"

# Install audient-evo-py backend into the GUI virtual environment
if [ -d "$HOME/audient-evo-py" ]; then
    "$SCRIPT_DIR/venv/bin/pip" install "$HOME/audient-evo-py"
else
    "$SCRIPT_DIR/venv/bin/pip" install git+https://github.com/vanzaho/audient-evo-py.git
fi

mkdir -p "$SCRIPT_DIR/presets"
mkdir -p "$HOME/.local/share/applications"

echo "Creating desktop launcher..."
cat << DESKTOP > "$HOME/.local/share/applications/evo4-control.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=Audient EVO Control
Comment=Graphical mixer and preamp controller for Audient EVO 4 and EVO 8
Exec=$SCRIPT_DIR/venv/bin/python $SCRIPT_DIR/evo_gui.py
Path=$SCRIPT_DIR
Icon=$SCRIPT_DIR/evo_app_icon.svg
StartupWMClass=evo4-control
Terminal=false
Categories=AudioVideo;Audio;Mixer;
DESKTOP

chmod +x "$HOME/.local/share/applications/evo4-control.desktop"
update-desktop-database "$HOME/.local/share/applications/" 2>/dev/null || true

echo "Done! Launch 'Audient EVO Control' from your application menu."
