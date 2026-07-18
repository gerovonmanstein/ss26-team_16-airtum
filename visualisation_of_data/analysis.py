import pandas as pd
import numpy as np


def compute_stats(df: pd.DataFrame, sensor: str) -> dict:
    series = df[sensor].dropna()
    if series.empty:
        return {}
    return {
        "count": int(series.count()),
        "mean": float(series.mean()),
        "min": float(series.min()),
        "max": float(series.max()),
        "std": float(series.std()),
    }


def top_hotspots(df: pd.DataFrame, sensor: str, n: int = 10) -> pd.DataFrame:
    cols = ["latitude", "longitude", sensor]
    if "altitude" in df.columns:
        cols.append("altitude")
    if "timestamp" in df.columns:
        cols.append("timestamp")
    sub = df[cols].dropna(subset=[sensor])
    return sub.nlargest(n, sensor).reset_index(drop=True)


def filter_by_altitude(df: pd.DataFrame, alt_min: float, alt_max: float) -> pd.DataFrame:
    if "altitude" not in df.columns:
        return df
    return df[(df["altitude"] >= alt_min) & (df["altitude"] <= alt_max)]
