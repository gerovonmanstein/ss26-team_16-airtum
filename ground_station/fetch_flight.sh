#!/usr/bin/env bash
# AirTUM — post-landing data extraction fallback (no radio link needed)
#
# Pulls the Pi 5's sensor CSVs + logs to the laptop over SSH and (optionally)
# renders a heatmap from the newest CSV. Works over:
#   - a phone hotspot both devices are on (see docs/raspberry_pi_5.md — the
#     Pi currently only knows one team member's hotspot; multi-hotspot access
#     is a flagged future task there), or
#   - a direct USB-C connection with the Pi in Ethernet-gadget mode.
#
# Usage:
#   ./fetch_flight.sh                 # pull into ./flight_data/<date>/
#   ./fetch_flight.sh --heatmap      # pull + render PM2_5 heatmap from newest CSV
#
# SSH password: not in this repo (public!) — get it from the team, see
# docs/raspberry_pi_5.md. Set up `ssh-copy-id air@airtum-pi.local` once and
# this script runs without a password prompt.
set -euo pipefail

PI_HOST="${PI_HOST:-air@airtum-pi.local}"
PI_DATA_DIR="${PI_DATA_DIR:-/home/air/sensor_data}"
DEST_DIR="flight_data/$(date +%Y-%m-%d)"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Pulling ${PI_HOST}:${PI_DATA_DIR}/ → ${DEST_DIR}/"
mkdir -p "$DEST_DIR"
rsync -avz --progress "${PI_HOST}:${PI_DATA_DIR}/" "$DEST_DIR/"

echo ""
echo "Done. Files in $DEST_DIR:"
ls -lh "$DEST_DIR"

if [[ "${1:-}" == "--heatmap" ]]; then
    NEWEST_CSV=$(ls -t "$DEST_DIR"/*.csv 2>/dev/null | head -1 || true)
    if [[ -z "$NEWEST_CSV" ]]; then
        echo "No CSV found in $DEST_DIR — nothing to render."
        exit 1
    fi
    echo ""
    echo "Rendering heatmap from $NEWEST_CSV ..."
    # Note: the Pi CSV (sensor_logger.py schema) has no GPS columns — GPS
    # lives in the FC .bin log. For geo-referenced heatmaps use
    # payload/scripts/parse_log.py on the .bin, or live_csv_adapter.py's
    # output. This call therefore expects a parse_log.py/adapter-schema CSV;
    # it will tell you clearly if the columns don't match.
    python3 "$REPO_DIR/payload/scripts/heatmap.py" "$NEWEST_CSV" --channel PM2_5
fi
