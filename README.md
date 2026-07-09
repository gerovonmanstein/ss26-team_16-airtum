# 🛩️ AirTUM — Autonomous Aerial Air Quality Monitor

**TU München · Cyber-Physical Systems & Robotics · SS 2026 · Team 16**

AirTUM is a 3D-printed fixed-wing UAV that flies autonomous survey missions while measuring air quality (PM2.5/PM10, CO₂, VOC, NOx, T/RH/pressure). It is built on the open-source [Flightory Lark](https://flightory.com/product/lark/) airframe with a custom sensor-bay nose, running ArduPlane for autonomous flight.

---

## How It Works

```
Mission Planning → Autonomous Flight → In-situ Sensing → MAVLink Telemetry → Data Analysis
```

1. A survey mission (waypoints / loiter pattern) is uploaded via **Mission Planner**
2. The aircraft flies autonomously; the **Raspberry Pi 5** companion computer reads all sensors at 1 Hz
3. Sensor data is forwarded to the **ArduPlane FC** as MAVLink `NAMED_VALUE_FLOAT` messages, logged to SD card, **and streamed live to the ground laptop** over the shared ELRS 2.4 GHz link (ExpressLRS MAVLink mode — see [`ground_station/`](ground_station/))
4. Live data feeds Mission Planner + custom visualizers in the field; after landing, Python scripts parse the `.bin` log into geo-tagged CSVs and interactive heatmaps

---

## Repository Structure

```
ss26-team_16-airtum/
├── README.md                        ← You are here
├── project_description.md           ← Project rationale, goals & timeline
├── docs/
│   ├── hardware_list.md             ← Full BOM with prices, Amazon links & lab availability
│   ├── lab_availability.md          ← Ranked CPS lab asset analysis (relevance, availability, cost saved)
│   ├── architecture.md              ← Wiring, UART assignments, MAVLink setup
│   └── nose_modification.md         ← CAD & print guide for the sensor-bay nose
├── 3d_models/
│   ├── STL/                         ← Print-ready STL files (fuselage, wings, tail, nose variants)
│   └── STEP/                        ← Editable STEP files for CAD modifications
├── finances/
│   ├── order_tracking.md            ← Who bought what and for how much
│   └── receipts/                    ← Purchase receipts
├── firmware/
│   └── ardupilot_params/
│       └── airtum_lark_v1.param     ← ArduPlane parameter file
├── payload/
│   ├── firmware/
│   │   ├── platformio.ini           ← PlatformIO project config
│   │   └── src/main.cpp             ← Sensor MCU firmware (ESP32-S3)
│   └── scripts/
│       ├── requirements.txt         ← Python dependencies
│       ├── parse_log.py             ← .bin → .csv converter
│       └── heatmap.py               ← GPS-overlaid pollution heatmap
├── ground_station/
│   ├── README.md                    ← Field guide: ELRS MAVLink telemetry → laptop
│   ├── start_telemetry.sh / .bat    ← MAVProxy fan-out launcher (UDP 14550 → 14551/14552)
│   ├── live_csv_adapter.py          ← Live MAVLink → parse_log.py-schema CSV for visualizers
│   └── fetch_flight.sh              ← Post-landing rsync fallback (Pi → laptop)
├── missions/
│   └── README.md                    ← Mission types & waypoint file guide
├── outreach/
│   ├── makerspaces.md               ← Makerspace comparison & contact e-mails (Experimenta, NxtSpace)
│   └── cps_lab_request.md           ← E-mail to CPS tutors confirming lab asset availability
└── cad/
    └── nose_bay/
        └── README.md                ← Sensor-bay nose modification guide
```

---

## Hardware at a Glance

| System | Component |
|---|---|
| Airframe | Flightory Lark — 1290 mm wingspan, LW-PLA + PETG, carbon spars |
| AUW | 1100–3000 g (our target: ~1300 g incl. sensor payload) |
| CG | 66 mm from wing leading edge |
| Cruise speed | 50–60 km/h (13.9–16.7 m/s) |
| Flight Controller | AtomRC F405-NAVI — ArduPlane |
| GPS | Matek M10Q-5883 |
| Motor / ESC | T-Motor F90 1300KV + BLHeli-S 40A |
| RC Link + Telemetry | ExpressLRS 2.4 GHz **MAVLink mode** — one shared link for RC control and MAVLink telemetry (Radiomaster Boxer + RP1 V2 Nano; SiK radio dropped 2026-07-09) |
| Companion Computer | Raspberry Pi 5 (replaced XIAO ESP32-S3 — see `PI5_SENSOR_SETUP_SESSION.md`) |
| PM sensor | Sensirion SPS30 (PM1/2.5/4/10) |
| CO₂ sensor | Sensirion SCD41 (CO₂, T, RH) |
| Environmental | Bosch BME680 (T, RH, pressure, VOC) — renamed from BME688, see Change Log |
| VOC/NOx | Sensirion SGP41 |
| Battery | 4S LiPo 5000 mAh (~50 min endurance) |

Full BOM with prices → [`docs/hardware_list.md`](docs/hardware_list.md)

---

## Build Steps

### 1 — Print the Airframe

- Download Lark STLs from [flightory.com/product/lark/](https://flightory.com/product/lark/)
- Print LW-PLA parts with: **0.25 mm layer, single wall, 3 % gyroid infill, 235 °C, 60 % flow, 0 % fan** (use Flightory Cura profile)
- Wings use **3 % cubic subdivision** infill (not gyroid)
- Print PETG parts (motor mount, wing root, boom clamp, locks, battery pad) with: **0.2 mm layer, 20 % grid infill, ~220 °C**
- Print the **AirTUM sensor-bay nose** from `cad/nose_bay/` in PETG — replaces the stock nose

### 2 — Wire Electronics

See [`docs/architecture.md`](docs/architecture.md) for the full wiring diagram. Key connections:

| FC Port | Connected to |
|---|---|
| UART1 | Matek M10Q GPS |
| UART2 | Raspberry Pi 5 (MAVLink2, 115200) |
| UART3 | ExpressLRS RX (MAVLink mode, 460800 — RC + telemetry) |
| UART4 | Free (was SiK telemetry radio — dropped 2026-07-09) |
| S1–S3 | Aileron, Elevator, Rudder servos |
| S4 | ESC |

### 3 — Configure ArduPlane

Load the parameter file via Mission Planner (Full Parameter List → Load from file):

```
firmware/ardupilot_params/airtum_lark_v1.param
```

### 4 — Set Up the Sensor Payload (Raspberry Pi 5)

```bash
# on the Pi
cd payload/sensors
bash install.sh    # installs deps + systemd units: diagnostic, logger, MAVLink bridge
```

<!-- The old XIAO ESP32-S3 flash step (payload/firmware/, pio run) was replaced 2026-07-09:
     the Pi 5 is the confirmed companion computer. payload/firmware/ is dead code pending
     the team's archive-vs-remove decision (see PI5_SENSOR_SETUP_SESSION.md). -->

### 4b — Set Up the Ground Station

See [`ground_station/README.md`](ground_station/README.md) — Boxer Backpack WiFi → MAVProxy fan-out → Mission Planner (UDP 14551) + custom visualizers (UDP 14552).

### 5 — Fly a Mission

1. Open Mission Planner → Flight Plan
2. Load a waypoint file from `missions/` or draw a new survey grid
3. Set altitude (50–120 m AGL recommended)
4. Upload, arm, hand-launch

### 6 — Analyse Data

```bash
cd payload/scripts
pip install -r requirements.txt
python parse_log.py path/to/flight.bin
python heatmap.py flight_data.csv
```

---

## Sensor Payload

The nose bay houses all sensors on a removable tray. The Raspberry Pi 5 reads them at 1 Hz and sends MAVLink `NAMED_VALUE_FLOAT` messages to the FC (`payload/sensors/mavlink_bridge.py`), which streams them live to the ground over the ELRS link.

| Sensor | Measures | Interface |
|---|---|---|
| Sensirion SPS30 | PM1.0, PM2.5, PM4, PM10 (µg/m³) | UART (5 V) |
| Sensirion SCD41 | CO₂ (ppm), T (°C), RH (%) | I²C (3.3 V) |
| Bosch BME680 | T, RH, pressure (hPa), VOC index | I²C (3.3 V) |
| Sensirion SGP41 | VOC index, NOx index | I²C (3.3 V) |

Nose design details → [`docs/nose_modification.md`](docs/nose_modification.md)

---

## Safety & Legal

> ⚠️ Always comply with **LuftVO** and **EU UAS Regulation 2019/947**.

- MTOW ~720 g → Open Category, A1/A3 — requires EU UAS operator registration
- Always maintain visual line of sight; have a safety observer present
- Set a geofence in Mission Planner before every flight
<!-- docs/preflight_checklist.md removed 2026-07-04: the file was never created, this was a dead link. See Change Log at the bottom of this file. -->


---

## License

- Firmware & scripts: **MIT**
- Hardware design files: **CC BY-SA 4.0**
- Flightory Lark airframe © Flightory (open-source)

---

## Change Log

- **2026-07-09** — ELRS MAVLink mode adopted (SiK 915 MHz radio dropped): "Hardware at a Glance", wiring table (UART3/UART4), "How It Works" and Build Steps updated; added `ground_station/` to the repo tree; Build Step 4 now points at the Pi 5 payload setup instead of the obsolete XIAO ESP32-S3 flash (old firmware's archive-vs-remove decision still pending with the team). Full reasoning: `docs/drone-telemetry-&-drone-to-ground-comms.md` Change Log.
- **2026-07-04** — Removed the `docs/preflight_checklist.md` link (repo tree + Safety & Legal section): the file was never created, so the README pointed at a dead link.
- **2026-07-04** — Sensor rename: BME688 → **BME680**. Flagged for the hardware team to confirm against the physical part — full reasoning in `docs/architecture.md`'s Change Log.
