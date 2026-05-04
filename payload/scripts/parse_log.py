#!/usr/bin/env python3
"""
parse_log.py — Convert an ArduPlane .bin flight log to a CSV file.

Extracts GPS position, altitude, and all AirTUM sensor channels
(NAMED_VALUE_FLOAT / NVAL messages) and merges them into a single
time-indexed DataFrame.

Usage:
    python parse_log.py <flight.bin> [--out <output.csv>]

Output columns:
    timestamp_s, lat, lon, alt_m,
    PM1_0, PM2_5, PM10, CO2_PPM, TEMP_C, RH_PCT, PRESSURE, VOC_IDX, NOX_IDX
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
from pymavlink import mavutil


SENSOR_CHANNELS = [
    "PM1_0", "PM2_5", "PM10",
    "CO2_PPM", "TEMP_C", "RH_PCT",
    "PRESSURE", "VOC_IDX", "NOX_IDX",
]


def parse_bin(log_path: Path) -> pd.DataFrame:
    mlog = mavutil.mavlink_connection(str(log_path), dialect="ardupilotmega")

    gps_rows = []
    nval_rows = []

    while True:
        msg = mlog.recv_match(blocking=False)
        if msg is None:
            break

        mtype = msg.get_type()

        # GPS position (ArduPilot log message type GPS)
        if mtype == "GPS":
            gps_rows.append({
                "timestamp_s": msg.TimeUS / 1e6,
                "lat":         msg.Lat,
                "lon":         msg.Lng,
                "alt_m":       msg.Alt,
            })

        # Sensor data (NAMED_VALUE_FLOAT logged as NVAL in .bin)
        elif mtype == "NVAL":
            name = msg.Name.rstrip("\x00")
            if name in SENSOR_CHANNELS:
                nval_rows.append({
                    "timestamp_s": msg.TimeUS / 1e6,
                    "name":        name,
                    "value":       msg.V,
                })

    if not gps_rows:
        sys.exit("No GPS data found in log.")
    if not nval_rows:
        sys.exit("No NVAL sensor data found. Check SERIAL2_PROTOCOL=2 and LOG_DISARMED=1.")

    gps_df  = pd.DataFrame(gps_rows).set_index("timestamp_s").sort_index()
    nval_df = pd.DataFrame(nval_rows)

    # Pivot sensor channels into columns
    sensor_df = (
        nval_df.pivot_table(index="timestamp_s", columns="name", values="value", aggfunc="last")
        .sort_index()
    )

    # Merge: forward-fill GPS to sensor timestamps
    combined = pd.merge_asof(
        sensor_df.reset_index(),
        gps_df.reset_index(),
        on="timestamp_s",
        direction="nearest",
        tolerance=2.0,   # seconds
    )

    # Ensure all sensor columns exist (fill missing with NaN)
    for ch in SENSOR_CHANNELS:
        if ch not in combined.columns:
            combined[ch] = float("nan")

    cols = ["timestamp_s", "lat", "lon", "alt_m"] + SENSOR_CHANNELS
    return combined[cols].dropna(subset=["lat", "lon"])


def main():
    parser = argparse.ArgumentParser(description="Convert ArduPlane .bin log to CSV")
    parser.add_argument("log", help="Path to .bin flight log")
    parser.add_argument("--out", default=None, help="Output CSV path (default: <log>.csv)")
    args = parser.parse_args()

    log_path = Path(args.log)
    out_path = Path(args.out) if args.out else log_path.with_suffix(".csv")

    print(f"Parsing {log_path} ...")
    df = parse_bin(log_path)
    df.to_csv(out_path, index=False)
    print(f"Saved {len(df)} rows → {out_path}")
    print(df.describe().to_string())


if __name__ == "__main__":
    main()
