import io
import pandas as pd
import streamlit as st
from pathlib import Path
from typing import List, Optional, Union

REQUIRED_COLS = {"latitude", "longitude"}

SENSOR_COLS = {
    "temperature", "humidity", "pm25", "pm10", "radiation",
    "precipitation", "co2", "no2", "o3", "wind_speed", "pressure", "rain_rate",
}

OPTIONAL_COLS = {"altitude", "timestamp"}
ALL_EXPECTED  = REQUIRED_COLS | SENSOR_COLS | OPTIONAL_COLS

SENSOR_CATEGORIES = {
    "Pollution":     ["pm25", "pm10", "co2", "no2", "o3"],
    "Weather":       ["temperature", "humidity", "wind_speed", "pressure"],
    "Radiation":     ["radiation"],
    "Precipitation": ["precipitation", "rain_rate"],
}

# (display name, short description, unit, category)
SENSOR_META = {
    "pm25":          ("PM2.5",        "Fine particulate matter",    "µg/m³",  "Pollution"),
    "pm10":          ("PM10",         "Coarse particulate matter",  "µg/m³",  "Pollution"),
    "co2":           ("CO₂",          "Carbon dioxide",             "ppm",    "Pollution"),
    "no2":           ("NO₂",          "Nitrogen dioxide",           "µg/m³",  "Pollution"),
    "o3":            ("O₃",           "Ozone",                      "µg/m³",  "Pollution"),
    "radiation":     ("Radiation",    "Ionising radiation",         "µSv/h",  "Radiation"),
    "temperature":   ("Temperature",  "Air temperature",            "°C",     "Weather"),
    "humidity":      ("Humidity",     "Relative humidity",          "%",      "Weather"),
    "wind_speed":    ("Wind speed",   "Wind speed",                 "m/s",    "Weather"),
    "pressure":      ("Air pressure", "Atmospheric pressure",       "hPa",    "Weather"),
    "precipitation": ("Precipitation","Rainfall",                   "mm",     "Precipitation"),
    "rain_rate":     ("Rain rate",    "Rainfall intensity",         "mm/h",   "Precipitation"),
}

SENSOR_ORDER = [
    "pm25", "pm10", "co2", "no2", "o3",
    "radiation",
    "temperature", "humidity", "wind_speed", "pressure",
    "precipitation", "rain_rate",
]

SENSOR_DESCRIPTIONS = {
    "pm25":          "Fine particles < 2.5 µm diameter. Penetrate deep into the lungs. WHO guideline: 15 µg/m³ annual mean.",
    "pm10":          "Particles < 10 µm diameter. Can irritate the upper respiratory tract. WHO guideline: 45 µg/m³ annual mean.",
    "co2":           "Carbon dioxide. Ambient outdoor air ≈ 415 ppm; elevated values indicate nearby combustion sources.",
    "no2":           "Nitrogen dioxide from combustion processes. WHO guideline: 10 µg/m³ annual mean.",
    "o3":            "Ground-level ozone from photochemical reactions. WHO guideline: 100 µg/m³ 8-hour mean.",
    "radiation":     "Ionising radiation. Natural background is typically 0.05–0.20 µSv/h.",
    "temperature":   "Air temperature at UAV flight altitude. May differ from ground level.",
    "humidity":      "Relative humidity at measurement altitude.",
    "wind_speed":    "Horizontal wind speed at UAV flight altitude.",
    "pressure":      "Atmospheric pressure at UAV flight altitude.",
    "precipitation": "Hourly rainfall intensity merged from Open-Meteo weather data.",
    "rain_rate":     "Instantaneous rainfall rate from the UAV rain sensor.",
}


def _detect_delimiter(sample: str) -> str:
    for delim in [",", ";", "\t", "|"]:
        if delim in sample.split("\n")[0]:
            return delim
    return ","


def _friendly_columns(cols: list) -> str:
    return ", ".join(f"`{c}`" for c in sorted(cols))


def load_csv(path: Union[str, Path, io.BytesIO]) -> Optional[pd.DataFrame]:
    # ── Read ──────────────────────────────────────────────────────────────────
    try:
        if isinstance(path, (str, Path)):
            raw = Path(path).read_bytes()
        else:
            raw = path.read()

        # Try UTF-8, fall back to latin-1
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            st.error(
                "**Cannot read file — encoding not recognised.**  \n"
                "Save the file as UTF-8 in Excel: *File → Save As → CSV UTF-8 (comma delimited)*."
            )
            return None

        # Reject obviously non-CSV content (e.g. binary uploads)
        if "\x00" in text[:4096]:
            st.error(
                "**The uploaded file does not look like a CSV.**  \n"
                "Please upload a plain-text comma-separated file (`.csv`)."
            )
            return None

        delim = _detect_delimiter(text[:2048])
        df    = pd.read_csv(io.StringIO(text), sep=delim, engine="python")

    except pd.errors.EmptyDataError:
        st.error("**The CSV file is empty.** Please upload a file with at least one data row.")
        return None
    except pd.errors.ParserError as e:
        st.error(
            f"**Failed to parse the CSV file.**  \n"
            f"Check that the file uses consistent delimiters (commas or semicolons).  \n"
            f"Parser detail: `{e}`"
        )
        return None
    except Exception as e:
        st.error(f"**Failed to read file:** `{e}`")
        return None

    if df.empty or len(df.columns) < 2:
        st.error(
            "**The CSV appears malformed** — fewer than 2 columns were detected.  \n"
            "Make sure the first row contains column headers and values are separated by commas."
        )
        return None

    # ── Normalise column names ────────────────────────────────────────────────
    df.columns = df.columns.str.strip().str.lower().str.replace(r"\s+", "_", regex=True)

    # ── Required columns ─────────────────────────────────────────────────────
    missing_req = REQUIRED_COLS - set(df.columns)
    if missing_req:
        found = _friendly_columns(list(df.columns[:10]))
        st.error(
            f"**Missing required column(s): {_friendly_columns(missing_req)}**  \n"
            f"Every CSV must have `latitude` and `longitude` columns.  \n"
            f"Columns found in your file: {found}"
            + (" …" if len(df.columns) > 10 else "")
        )
        return None

    # ── Coerce numerics ───────────────────────────────────────────────────────
    df["latitude"]  = pd.to_numeric(df["latitude"],  errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

    for col in (SENSOR_COLS | (OPTIONAL_COLS - {"timestamp"})) & set(df.columns):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        if df["timestamp"].isna().all():
            st.warning(
                "**`timestamp` column could not be parsed** — time chart and filters are disabled.  \n"
                "Expected format: `2024-06-15 09:00:00`"
            )
    else:
        st.info(
            "**No `timestamp` column found** — time chart and historical filters are disabled.  \n"
            "Add a column named `timestamp` in format `YYYY-MM-DD HH:MM:SS` to enable them."
        )

    # ── Validate lat / lon ranges ─────────────────────────────────────────────
    valid_lat = df["latitude"].between(-90, 90)
    valid_lon = df["longitude"].between(-180, 180)
    before    = len(df)
    df        = df[valid_lat & valid_lon & df["latitude"].notna() & df["longitude"].notna()]
    dropped   = before - len(df)

    if dropped:
        st.warning(
            f"**Dropped {dropped} row(s)** with missing or out-of-range coordinates  \n"
            f"(latitude must be −90…90, longitude −180…180)."
        )

    if df.empty:
        st.error(
            "**No valid rows remain after validation.**  \n"
            "Check that `latitude` and `longitude` columns contain decimal numbers, "
            "e.g. `49.1427` and `9.2109`."
        )
        return None

    # ── Sensor column feedback ────────────────────────────────────────────────
    found_sensors    = SENSOR_COLS & set(df.columns)
    missing_sensors  = SENSOR_COLS - set(df.columns)

    if not found_sensors:
        st.warning(
            "**No sensor columns recognised.**  \n"
            "The map will load but there is nothing to visualise.  \n"
            f"Supported sensor names: {_friendly_columns(SENSOR_COLS)}"
        )

    if missing_sensors:
        names = sorted(SENSOR_META[s][0] if s in SENSOR_META else s for s in missing_sensors)
        st.info(f"Optional sensors not found (will be hidden): *{', '.join(names)}*")

    return df.reset_index(drop=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def available_sensors(df: pd.DataFrame) -> List[str]:
    return [c for c in SENSOR_ORDER if c in df.columns]


def sensors_for_category(category: str, df: pd.DataFrame) -> List[str]:
    return [s for s in SENSOR_CATEGORIES.get(category, []) if s in df.columns]


def available_categories(df: pd.DataFrame) -> List[str]:
    return [cat for cat in SENSOR_CATEGORIES if sensors_for_category(cat, df)]


def sensor_label(sensor: str) -> str:
    if sensor in SENSOR_META:
        name, _, unit, _ = SENSOR_META[sensor]
        return f"{name} ({unit})"
    return sensor


def sensor_radio_label(sensor: str) -> str:
    if sensor in SENSOR_META:
        name, desc, unit, _ = SENSOR_META[sensor]
        return f"{name} — {desc} ({unit})"
    return sensor


def sensor_unit(sensor: str) -> str:
    return SENSOR_META[sensor][2] if sensor in SENSOR_META else ""


def sensor_description(sensor: str) -> str:
    return SENSOR_DESCRIPTIONS.get(sensor, "")
