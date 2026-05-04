# 🛩️ AirTUM — Autonomous Aerial Air Quality Monitor

**TU München · Cyber-Physical Systems & Robotics · SS 2026 · Team 16**

---

## Overview

**AirTUM** is an autonomous fixed-wing UAV platform built on the open-source [Flightory Lark](https://flightory.com/product/lark/) airframe, 3D-printed in LW-PLA, and equipped with a modular nose-mounted **atmospheric sensor payload**. The aircraft flies pre-programmed survey missions using **ArduPlane** (ArduPilot), collecting geo-tagged measurements of particulate matter (PM2.5/PM10), CO₂, VOCs, temperature, humidity, and barometric pressure at varying altitudes.

The project demonstrates a complete cyber-physical system loop:

```
Mission Planning → Autonomous Flight → In-situ Sensing → Telemetry → Ground-Station Analysis
```

---

## Key Features

| Feature | Details |
|---|---|
| **Airframe** | Flightory Lark (3D-printed LW-PLA + PETG, carbon spars) |
| **Autopilot** | ArduPlane on SpeedyBee F405 Wing FC |
| **Navigation** | Matek M10Q-5883 GPS + compass, barometric altitude |
| **Sensor Payload** | PM2.5/PM10, CO₂, VOC, T/RH, pressure — nose-mounted bay |
| **Data Link** | MAVLink telemetry via SiK 915 MHz radio + ExpressLRS 2.4 GHz RC |
| **Ground Station** | Mission Planner / QGroundControl + Python post-processing |
| **Power** | 4S LiPo 5000 mAh (~45–60 min endurance) |
| **Wingspan** | ~1000 mm (Lark standard) |
| **MTOW** | ~650–750 g (incl. payload) |

---

## Repository Structure

```
ss26-team_16-airtum/
├── README.md                    ← This file
├── hardware_list.md             ← Full BOM with prices & links
├── project_description.md       ← Detailed project rationale & approach
├── docs/
│   ├── architecture.md          ← System architecture & wiring diagram
│   └── nose_modification.md     ← 3D-print nose bay design guide
├── firmware/
│   └── ardupilot_params/        ← ArduPlane parameter files (.param)
├── payload/
│   ├── firmware/                ← Sensor MCU firmware (Arduino/PlatformIO)
│   └── scripts/                 ← Python data-parsing & visualisation
├── missions/
│   └── *.waypoints              ← Mission Planner waypoint files
└── cad/
    └── nose_bay/                ← Modified nose STL / STEP files
```

---

## Quick Start

### 1 — Print the Airframe

1. Download the Flightory Lark STL files from [flightory.com/product/lark/](https://flightory.com/product/lark/).
2. Print standard parts in **LW-PLA** at 230–240 °C with 0.4 mm nozzle, 2–3 perimeters, 5–10 % gyroid infill.
3. Print high-stress parts (motor mount, wing root, boom clamp) in **PETG**.
4. Replace the stock nose section with the **AirTUM sensor-bay nose** from `cad/nose_bay/`.

### 2 — Assemble Electronics

See [`docs/architecture.md`](docs/architecture.md) for the full wiring diagram.

Key connections:
- FC UART1 → GPS (MAVLink)
- FC UART2 → Sensor MCU (MAVLink passthrough / serial)
- FC UART3 → ExpressLRS receiver (CRSF)
- FC servo outputs → Aileron (S1), Elevator (S2), Rudder (S3)
- ESC → Motor (T-Motor F90 1300KV)

### 3 — Flash & Configure ArduPlane

```bash
# Using Mission Planner or MAVProxy
# Load parameter file:
firmware/ardupilot_params/airtum_lark_v1.param
```

Critical parameters:
```
ARSPD_FBW_MIN  = 11        # m/s stall speed + margin
ARSPD_FBW_MAX  = 22        # m/s max cruise
TRIM_THROTTLE  = 45        # % cruise throttle
WP_LOITER_RAD  = 40        # m loiter radius
TECS_CRUISE_SPD = 14       # m/s cruise speed
```

### 4 — Flash Sensor Payload Firmware

```bash
cd payload/firmware
# PlatformIO
pio run --target upload
```

### 5 — Plan & Fly a Mission

1. Open **Mission Planner** → Flight Plan.
2. Load a waypoint file from `missions/`.
3. Set survey altitude (recommended: 50–120 m AGL for area surveys).
4. Upload to aircraft, arm, and launch (hand-launch or bungee).

---

## Sensor Payload

The nose bay houses a compact sensor stack communicating over I²C/UART to a dedicated **Seeed XIAO ESP32-S3** co-processor, which forwards geo-tagged NMEA+sensor frames to the FC via MAVLink `NAMED_VALUE_FLOAT` messages.

| Sensor | Parameter | Interface |
|---|---|---|
| Sensirion SPS30 | PM1.0, PM2.5, PM4, PM10 (µg/m³) | UART / I²C |
| Sensirion SCD41 | CO₂ (ppm), T (°C), RH (%) | I²C |
| Bosch BME688 | T, RH, pressure, VOC index | I²C |
| Sensirion SGP41 | VOC + NOx index | I²C |

All sensors share a 3.3 V rail; the SPS30 laser particle counter requires 5 V (supplied via FC 5 V BEC).

---

## Data Pipeline

```
[Sensor MCU] --MAVLink UART--> [ArduPlane FC] --MAVLink RF--> [Ground Station]
                                      |
                               [microSD log]
                                      |
                              [post-flight CSV]
                                      |
                           [Python analysis scripts]
                                      |
                          [Geo-tagged heatmaps / plots]
```

Post-processing scripts in `payload/scripts/` parse `.bin` ArduPilot logs and produce:
- Time-series plots of all sensor channels
- GPS-overlaid pollution heatmaps (folium / matplotlib)
- Altitude-stratified concentration profiles

---

## Safety & Legal

> ⚠️ **Always comply with local aviation regulations (LuftVO / EU UAS Regulation 2019/947).**

- Aircraft MTOW < 900 g → **UAS Category Open, Subcategory A1/A3**
- Fly only in designated areas, away from people and controlled airspace
- Always have a visual observer present
- Carry a valid UAS operator registration (EU UAS operator ID)
- Pre-flight checklist mandatory (see `docs/preflight_checklist.md`)

---

## Team

| Name | Role |
|---|---|
| Team 16 | TUM Cyber-Physical Systems & Robotics SS 2026 |

---

## License

Hardware design files: **CC BY-SA 4.0**
Software / firmware: **MIT License**

Flightory Lark airframe design © Flightory — used under their open-source terms.
