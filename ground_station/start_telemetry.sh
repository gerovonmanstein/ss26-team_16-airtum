#!/usr/bin/env bash
# AirTUM — ground-station telemetry fan-out (Linux/macOS; Windows: start_telemetry.bat)
#
# The Boxer's TX Backpack pushes MAVLink as UDP to port 14550, but only ONE
# process can bind that port. This script runs MAVProxy as a hub that binds
# 14550 and mirrors the full stream to:
#   127.0.0.1:14551 → Mission Planner / QGroundControl
#   127.0.0.1:14552 → live_csv_adapter.py / custom visualization scripts
# Add more --out lines for more consumers — every consumer sees identical data.
#
# Prerequisites: laptop is on the Backpack's WiFi (AP `ExpressLRS TX Backpack
# XXXXXX`, password `expresslrs`) or the shared hotspot; pip install -r
# ground_station/requirements.txt. See ground_station/README.md.
set -euo pipefail

if ! command -v mavproxy.py >/dev/null 2>&1; then
    echo "mavproxy.py not found — run: pip install -r $(dirname "$0")/requirements.txt"
    exit 1
fi

echo "AirTUM telemetry fan-out: UDP 14550 (Backpack) → 14551 (Mission Planner) + 14552 (visualizers)"
echo "Connect Mission Planner to UDP port 14551. Ctrl-C stops the fan-out."

exec mavproxy.py \
    --master=udp:0.0.0.0:14550 \
    --out=udp:127.0.0.1:14551 \
    --out=udp:127.0.0.1:14552 \
    --streamrate=-1
