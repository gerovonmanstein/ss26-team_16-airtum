#!/usr/bin/env python3
"""
AirTUM — Live CSV Adapter (ground laptop)

Listens to the MAVLink telemetry fan-out (UDP 14552, see start_telemetry.sh)
and writes a CSV in EXACTLY the schema payload/scripts/parse_log.py produces
from a post-flight .bin log:

    timestamp_s, lat, lon, alt_m,
    PM1_0, PM2_5, PM10, CO2_PPM, TEMP_C, RH_PCT, PRESSURE, VOC_IDX, NOX_IDX
    (+ PM4_0, GEIGER_CPM — new channels, appended after the original columns
     so existing consumers that index by name are unaffected)

Why: the visualization modules (coordinating with Iman, @zkcimn) are written
once against this schema and work unchanged whether the data is live (this
adapter, in the field) or post-flight (parse_log.py on the .bin log). Same
idea as parse_log.py: sensor values are paired with the most recent GPS fix.

A row is written every second (matching the Pi's 1 Hz sensor rate), stamped
with the time since this adapter started — parse_log.py's timestamps are
also relative (FC boot time), so consumers already treat them as relative.

Usage:
    python3 live_csv_adapter.py                       # udpin:0.0.0.0:14552 → flight_live.csv
    python3 live_csv_adapter.py --port 14552 --out flight_live.csv
    python3 live_csv_adapter.py --connect udpin:0.0.0.0:14552 -v
"""

import argparse
import csv
import logging
import signal
import sys
import time
from pathlib import Path

# parse_log.py's SENSOR_CHANNELS, in its order, then the new channels.
LEGACY_CHANNELS = [
    "PM1_0", "PM2_5", "PM10",
    "CO2_PPM", "TEMP_C", "RH_PCT",
    "PRESSURE", "VOC_IDX", "NOX_IDX",
]
NEW_CHANNELS = ["PM4_0", "GEIGER_CPM"]
SENSOR_CHANNELS = LEGACY_CHANNELS + NEW_CHANNELS

CSV_COLUMNS = ["timestamp_s", "lat", "lon", "alt_m"] + SENSOR_CHANNELS

log = logging.getLogger("live_csv_adapter")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AirTUM live MAVLink → CSV adapter (parse_log.py schema)"
    )
    parser.add_argument("--connect", default=None,
                        help="pymavlink connection string (overrides --port)")
    parser.add_argument("--port", type=int, default=14552,
                        help="UDP port from the MAVProxy fan-out (default 14552)")
    parser.add_argument("--out", type=Path, default=Path("flight_live.csv"))
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    from pymavlink import mavutil  # after argparse so --help works without it

    conn_str = args.connect or f"udpin:0.0.0.0:{args.port}"
    log.info("Listening on %s — writing %s", conn_str, args.out)
    log.info("(Start ground_station/start_telemetry.sh first — it feeds this port)")

    conn = mavutil.mavlink_connection(conn_str)

    running = True

    def _stop(_signum, _frame):
        nonlocal running
        log.info("Shutdown signal received")
        running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    start = time.monotonic()
    latest_gps: dict = {"lat": None, "lon": None, "alt_m": None}
    latest_sensors: dict = {}
    write_header = not args.out.exists()
    rows = 0

    with open(args.out, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if write_header:
            writer.writeheader()
            f.flush()

        next_row_at = time.monotonic() + 1.0
        while running:
            msg = conn.recv_match(
                type=["NAMED_VALUE_FLOAT", "GLOBAL_POSITION_INT"],
                blocking=True, timeout=1.0,
            )

            if msg is not None:
                mtype = msg.get_type()
                if mtype == "GLOBAL_POSITION_INT":
                    latest_gps = {
                        "lat": msg.lat / 1e7,
                        "lon": msg.lon / 1e7,
                        # relative_alt = mm above home — matches the mission's
                        # AGL framing better than AMSL for heatmaps
                        "alt_m": msg.relative_alt / 1000.0,
                    }
                elif mtype == "NAMED_VALUE_FLOAT":
                    name = msg.name.rstrip("\x00")
                    if name in SENSOR_CHANNELS:
                        latest_sensors[name] = round(msg.value, 3)

            now = time.monotonic()
            if now >= next_row_at:
                next_row_at = now + 1.0
                if latest_sensors and latest_gps["lat"] is not None:
                    row = {"timestamp_s": round(now - start, 2), **latest_gps}
                    for ch in SENSOR_CHANNELS:
                        row[ch] = latest_sensors.get(ch, "")
                    writer.writerow(row)
                    f.flush()
                    rows += 1
                    if rows % 30 == 0:
                        log.info("Rows written: %d (last: PM2_5=%s, alt=%s m)",
                                 rows, row.get("PM2_5", "—"), row.get("alt_m", "—"))
                elif rows == 0:
                    log.debug("Waiting for first GPS fix + sensor data...")

    log.info("Stopped. Rows written: %d → %s", rows, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
