# CPS-AIR TUM — UAV Environmental Monitoring Visualization

Interactive dashboard for visualizing environmental sensor data collected by an autonomous fixed-wing UAV flying over Heilbronn, Germany.

## Quick Start

```bash
# 1. Navigate to the visualization directory
cd visualization

# 2. Create and activate a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate      # macOS/Linux
# .venv\Scripts\activate       # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The browser will open automatically at `http://localhost:8501`.

## CSV Format

Place your flight data CSV anywhere and upload it via the sidebar, or provide the path directly. The expected columns are:

```
timestamp,latitude,longitude,altitude,temperature,humidity,pm25,pm10,radiation
```

| Column | Required | Description |
|---|---|---|
| `latitude` | **Yes** | GPS latitude (decimal degrees) |
| `longitude` | **Yes** | GPS longitude (decimal degrees) |
| `altitude` | No | Altitude in metres above ground |
| `timestamp` | No | ISO-8601 datetime — enables time chart |
| `pm25` | No | Fine particulate matter (µg/m³) |
| `pm10` | No | Coarse particulate matter (µg/m³) |
| `radiation` | No | Ionising radiation (µSv/h) |
| `temperature` | No | Air temperature (°C) |
| `humidity` | No | Relative humidity (%) |

Missing columns are handled gracefully — the app will show a warning and disable the affected features rather than crashing.

## Features

- **Interactive 3D map** — PyDeck HexagonLayer with elevation driven by sensor value
- **Measurement scatter** — individual points coloured by sensor intensity
- **Flight path overlay** — the UAV route reconstructed from GPS + timestamp order
- **Sensor selector** — PM2.5, PM10, radiation, temperature, humidity
- **Statistics panel** — mean, min, max, std dev, sample count
- **Top-10 hotspot table** — highest readings with location
- **Time chart** — sensor value over flight duration (requires `timestamp`)
- **Altitude filter** — compare readings across altitude bands

## Project Structure

```
visualization/
├── app.py            # Streamlit entry point and UI layout
├── data_loader.py    # CSV ingestion, validation, type coercion
├── analysis.py       # Statistics and hotspot extraction
├── map_layers.py     # PyDeck layer builders (hex, scatter, path)
├── requirements.txt  # Python dependencies
└── README.md
```

## ArduPilot Integration

The UAV runs ArduPilot for autonomous flight. The sensor payload logs data to CSV during the mission. After landing, copy the CSV from the flight computer and upload it here — no external services required.
