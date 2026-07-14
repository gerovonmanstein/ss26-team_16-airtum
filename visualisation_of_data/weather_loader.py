"""
Fetches real-time and historical weather for Heilbronn from the Open-Meteo API.
No API key required.
"""
import requests
import pandas as pd
import streamlit as st
from typing import Optional, Dict, Any

HEILBRONN_LAT = 49.1427
HEILBRONN_LON = 9.2109
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
_TIMEOUT = 6


@st.cache_data(ttl=300)
def get_current_weather() -> Optional[Dict[str, Any]]:
    """Current conditions in Heilbronn — cached 5 min."""
    try:
        r = requests.get(
            _FORECAST_URL,
            params={
                "latitude": HEILBRONN_LAT,
                "longitude": HEILBRONN_LON,
                "current": (
                    "temperature_2m,relative_humidity_2m,"
                    "precipitation,wind_speed_10m,weather_code"
                ),
                "timezone": "Europe/Berlin",
            },
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        c = r.json().get("current", {})
        return {
            "temperature": c.get("temperature_2m"),
            "humidity": c.get("relative_humidity_2m"),
            "precipitation": c.get("precipitation"),
            "wind_speed": c.get("wind_speed_10m"),
            "weather_code": c.get("weather_code"),
        }
    except Exception:
        return None


@st.cache_data(ttl=3600)
def _fetch_archive(start_date: str, end_date: str) -> Optional[pd.DataFrame]:
    """Hourly archive data — cached 1 hr."""
    try:
        r = requests.get(
            _ARCHIVE_URL,
            params={
                "latitude": HEILBRONN_LAT,
                "longitude": HEILBRONN_LON,
                "start_date": start_date,
                "end_date": end_date,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation",
                "timezone": "Europe/Berlin",
            },
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        h = r.json().get("hourly", {})
        return pd.DataFrame({
            "_hour": pd.to_datetime(h["time"]),
            "temperature": h["temperature_2m"],
            "humidity": h["relative_humidity_2m"],
            "precipitation": h["precipitation"],
        })
    except Exception:
        return None


def enrich_with_weather(df: pd.DataFrame) -> pd.DataFrame:
    """
    Merge historical temperature, humidity, and precipitation into the flight
    DataFrame by rounding each row's timestamp to the nearest hour.
    Only adds columns that aren't already present in the CSV.
    """
    if "timestamp" not in df.columns or df["timestamp"].isna().all():
        return df

    ts = df["timestamp"].dropna()
    start = ts.min().strftime("%Y-%m-%d")
    end = ts.max().strftime("%Y-%m-%d")

    wx = _fetch_archive(start, end)
    if wx is None:
        return df

    # Only pull weather columns that the CSV doesn't already have
    want = [c for c in ["temperature", "humidity", "precipitation"] if c not in df.columns]
    if not want:
        return df

    df = df.copy()
    df["_hour"] = df["timestamp"].dt.floor("h")
    merged = df.merge(wx[["_hour"] + want], on="_hour", how="left")
    merged.drop(columns=["_hour"], inplace=True)
    return merged


def weather_code_label(code: Optional[int]) -> str:
    if code is None:
        return "—"
    table = {
        0: "Clear sky", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Foggy", 48: "Icy fog",
        51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
        61: "Light rain", 63: "Rain", 65: "Heavy rain",
        71: "Light snow", 73: "Snow", 75: "Heavy snow",
        80: "Showers", 81: "Rain showers", 82: "Violent showers",
        95: "Thunderstorm", 96: "Thunderstorm + hail", 99: "Heavy thunderstorm",
    }
    return table.get(code, f"Code {code}")
