#!/usr/bin/env python3
"""
heatmap.py — Generate an interactive GPS-overlaid pollution heatmap.

Reads a CSV produced by parse_log.py and creates a Folium HTML map
with a heatmap layer for a chosen sensor channel.

Usage:
    python heatmap.py <flight_data.csv> [--channel PM2_5] [--out map.html]

Available channels:
    PM1_0, PM2_5, PM10, CO2_PPM, TEMP_C, RH_PCT, PRESSURE, VOC_IDX, NOX_IDX
"""

import argparse
from pathlib import Path

import folium
import numpy as np
import pandas as pd
from folium.plugins import HeatMap


CHANNEL_LABELS = {
    "PM1_0":    "PM1.0 (µg/m³)",
    "PM2_5":    "PM2.5 (µg/m³)",
    "PM10":     "PM10 (µg/m³)",
    "CO2_PPM":  "CO₂ (ppm)",
    "TEMP_C":   "Temperature (°C)",
    "RH_PCT":   "Relative Humidity (%)",
    "PRESSURE": "Pressure (hPa)",
    "VOC_IDX":  "VOC Index",
    "NOX_IDX":  "NOx Index",
}


def build_heatmap(df: pd.DataFrame, channel: str, out_path: Path):
    if channel not in df.columns:
        raise ValueError(f"Column '{channel}' not found. Available: {list(df.columns)}")

    df = df.dropna(subset=["lat", "lon", channel])
    if df.empty:
        raise ValueError("No valid rows after dropping NaN values.")

    # Normalise values to [0, 1] for heatmap intensity
    vmin, vmax = df[channel].min(), df[channel].max()
    df = df.copy()
    df["intensity"] = (df[channel] - vmin) / (vmax - vmin + 1e-9)

    centre = [df["lat"].mean(), df["lon"].mean()]
    m = folium.Map(location=centre, zoom_start=15, tiles="OpenStreetMap")

    # Heatmap layer
    heat_data = df[["lat", "lon", "intensity"]].values.tolist()
    HeatMap(heat_data, radius=12, blur=10, min_opacity=0.4).add_to(m)

    # Flight path
    path_coords = df[["lat", "lon"]].values.tolist()
    folium.PolyLine(path_coords, color="blue", weight=1.5, opacity=0.6).add_to(m)

    # Start / end markers
    folium.Marker(path_coords[0],  popup="Start", icon=folium.Icon(color="green")).add_to(m)
    folium.Marker(path_coords[-1], popup="End",   icon=folium.Icon(color="red")).add_to(m)

    label = CHANNEL_LABELS.get(channel, channel)
    title = (
        f'<h4 style="position:fixed;top:10px;left:60px;z-index:1000;'
        f'background:white;padding:4px 8px;border-radius:4px;">'
        f'AirTUM — {label} | min {vmin:.1f} · max {vmax:.1f}</h4>'
    )
    m.get_root().html.add_child(folium.Element(title))

    m.save(str(out_path))
    print(f"Heatmap saved → {out_path}  ({len(df)} points, {label})")


def main():
    parser = argparse.ArgumentParser(description="Generate AirTUM pollution heatmap")
    parser.add_argument("csv",       help="Path to flight_data.csv from parse_log.py")
    parser.add_argument("--channel", default="PM2_5",
                        help=f"Sensor channel to plot (default: PM2_5). Options: {list(CHANNEL_LABELS)}")
    parser.add_argument("--out",     default=None, help="Output HTML path (default: <csv>_<channel>.html)")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    out_path = Path(args.out) if args.out else csv_path.with_name(
        f"{csv_path.stem}_{args.channel}.html"
    )

    df = pd.read_csv(csv_path)
    build_heatmap(df, args.channel, out_path)


if __name__ == "__main__":
    main()
