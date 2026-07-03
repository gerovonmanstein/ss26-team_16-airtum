# AirTUM — Project Description

**TU München · Cyber-Physical Systems & Robotics · SS 2026 · Team 16**

---

## Motivation

Ground-based air quality monitoring networks are sparse and expensive. Small fixed-wing UAVs can fill this gap: they are cheap, energy-efficient, and can fly repeatable transects at 30–200 m AGL — the altitude range most relevant for human exposure and atmospheric boundary-layer research.

AirTUM turns a 3D-printed hobbyist glider into an autonomous atmospheric sensor platform, covering the full CPS engineering cycle: mechanical design, embedded firmware, autonomous flight control, wireless telemetry, and data analysis.

---

## Goals

| Priority | Goal |
|---|---|
| P0 | Fly the Flightory Lark autonomously with ArduPlane (FBWA + AUTO modes) |
| P0 | Collect geo-tagged PM2.5, CO₂, VOC, T/RH data during flight |
| P1 | Stream live sensor readings to the ground station via MAVLink |
| P1 | Post-process flight logs into geo-referenced pollution maps |
| P2 | Vertical profiling — compare measurements at multiple altitudes |
| P2 | Validate UAV readings against a ground reference station |

---

## Why the Flightory Lark?

| Property | Why it matters |
|---|---|
| Conventional tractor layout with distinct nose | Easy to modify for a sensor bay without affecting aerodynamics |
| LW-PLA construction | Very low structural weight; large payload margin |
| 1290 mm wingspan, AUW 1100–3000 g | Stable in light wind; hand-launchable; generous payload range |
| Cruise at 50–60 km/h, CG at 66 mm from LE | Well-characterised aerodynamics (CFD + real flight tested) |
| Open STL + STEP files | Nose can be redesigned in CAD and reprinted |
| Active community | Build logs and ArduPilot configs available |

Alternatives considered and rejected: Flightory Mini Plank (flying wing — no nose), Skywalker X8 (heavy, expensive), custom design (too time-consuming).

---

## System Overview

The aircraft has two embedded computers:

1. **AtomRC F405-NAVI** running ArduPlane — handles flight control, GPS navigation, MAVLink routing, and SD card logging
2. **Seeed XIAO ESP32-S3** in the nose bay — reads all air quality sensors at 1 Hz and forwards data to the FC as MAVLink `NAMED_VALUE_FLOAT` messages

On the ground, Mission Planner receives live telemetry via a SiK 915 MHz radio and logs everything. After landing, Python scripts convert the `.bin` flight log to CSV and generate interactive geo-tagged heatmaps.

Full wiring and configuration details → [`docs/architecture.md`](docs/architecture.md)

---

## Sensor Choices

| Sensor | Measures | Why chosen |
|---|---|---|
| Sensirion SPS30 | PM1/2.5/4/10 | Laser scattering, size-binned, self-cleaning fan, widely used in research |
| Sensirion SCD41 | CO₂, T, RH | Photoacoustic NDIR, tiny, low power, integrated T/RH compensation |
| Bosch BME680 (renamed from BME688, see Change Log) | T, RH, pressure, VOC | 4-in-1, 3×3 mm, pressure cross-checks GPS altitude |
| Sensirion SGP41 | VOC + NOx index | Dedicated MOX sensor; cross-validates BME680 VOC channel |

---

## Nose Modification

The stock Lark nose is replaced with a PETG sensor-bay nose that:
- Keeps the same external aerodynamic profile (no re-trimming needed)
- Has 4× side air inlet ports (not at the stagnation point) covered with stainless mesh
- Holds a removable sensor tray (M2 screws, snap-fit)
- Routes cables through a sealed channel to the FC bay

Full design and print guide → [`docs/nose_modification.md`](docs/nose_modification.md)

---

## Mission Types

| Type | Pattern | Altitude | Use case |
|---|---|---|---|
| Area survey | Lawnmower grid, 200 m spacing | 80 m AGL | Horizontal pollution mapping |
| Vertical profile | Loiter circles, 5 altitudes | 30–150 m AGL | Boundary-layer structure |
| Transect | Point-to-point | Constant | Upwind/downwind source comparison |

---

## Project Timeline

| Week | Milestone |
|---|---|
| 1–2 | Print airframe, assemble mechanics |
| 3 | Wire electronics, bench-test FC + GPS |
| 4 | First manual flight (FBWA), trim aircraft |
| 5 | Integrate sensor payload, bench-test all sensors |
| 6 | First autonomous flight (AUTO mode) |
| 7 | Full sensor payload flight, validate data |
| 8 | Area survey mission + heatmap generation |
| 9 | Vertical profiling mission |
| 10–12 | Data analysis, report, final presentation |

---

## Expected Outcomes

1. Flying autonomous UAV with integrated air-quality sensor payload
2. Geo-tagged datasets of PM2.5, CO₂, VOC, T/RH at multiple altitudes
3. Interactive pollution heatmaps of the survey area
4. Open-source hardware (nose STL) and firmware published in this repository

---

## Change Log

- **2026-07-04** — Sensor rename: BME688 → **BME680** in the Sensor Choices table. Flagged for the hardware team to confirm against the physical part — full reasoning in `docs/architecture.md`'s Change Log.
