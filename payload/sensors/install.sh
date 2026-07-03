#!/usr/bin/env bash
# AirTUM — installs the boot-time diagnostic + sensor logger as systemd services.
# Run on the Pi itself: bash install.sh
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SENSORS_DIR="$REPO_DIR/payload/sensors"

echo "Installing Python dependencies..."
pip3 install -r "$SENSORS_DIR/requirements.txt" --break-system-packages

echo "Installing systemd unit files..."
sudo cp "$SENSORS_DIR/systemd/sensor-diagnostic.service" /etc/systemd/system/
sudo cp "$SENSORS_DIR/systemd/sensor-logger.service" /etc/systemd/system/

echo "Note: the unit files assume the repo lives at /home/air/airtum — edit"
echo "WorkingDirectory / ExecStart in both .service files first if yours is elsewhere."

sudo systemctl daemon-reload
sudo systemctl enable --now sensor-diagnostic.service
sudo systemctl enable --now sensor-logger.service

echo ""
echo "Done. Check status with:"
echo "  systemctl status sensor-diagnostic.service"
echo "  systemctl status sensor-logger.service"
echo "  journalctl -u sensor-logger.service -f"
