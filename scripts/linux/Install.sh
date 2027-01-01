#!/bin/sh
# Creates the Control Centre launcher using this copy's own location.
set -e
DIR=$(cd "$(dirname "$0")/../.." && pwd)   # project root

[ -x "$DIR/venv/bin/python" ] || python3 -m venv "$DIR/venv"
"$DIR/venv/bin/python" -c 'import PySide6' 2>/dev/null || "$DIR/venv/bin/pip" install PySide6

APPS="$HOME/.local/share/applications"
DESKTOP=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
mkdir -p "$APPS" "$DESKTOP"

cat > "$APPS/ControlCentre.desktop" << ENTRY
[Desktop Entry]
Type=Application
Name=Control Centre
Comment=Manage local virtual machines
Exec="$DIR/venv/bin/python" "$DIR/app.py"
Path=$DIR
Icon=$DIR/res/images/Server.svg
Terminal=false
Categories=System;
ENTRY

cp "$APPS/ControlCentre.desktop" "$DESKTOP/"
chmod +x "$DESKTOP/ControlCentre.desktop"
echo "Installed Control Centre."