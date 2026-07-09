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
sudo cp "$SENSORS_DIR/systemd/mavlink-bridge.service" /etc/systemd/system/

echo "Note: the unit files assume the repo lives at /home/air/airtum — edit"
echo "WorkingDirectory / ExecStart in the .service files first if yours is elsewhere."

sudo systemctl daemon-reload
sudo systemctl enable --now sensor-diagnostic.service
sudo systemctl enable --now sensor-logger.service
sudo systemctl enable --now mavlink-bridge.service

echo ""
echo "Done. Check status with:"
echo "  systemctl status sensor-diagnostic.service"
echo "  systemctl status sensor-logger.service"
echo "  systemctl status mavlink-bridge.service"
echo "  journalctl -u sensor-logger.service -f"
echo ""
echo "Reminder for the MAVLink bridge (FC UART link over GPIO14/15):"
echo "  - /boot/firmware/config.txt must have enable_uart=1"
echo "  - the serial login console must be DISABLED (raspi-config -> Interface -> Serial)"
