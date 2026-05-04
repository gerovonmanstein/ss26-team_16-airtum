# AirTUM — Project Description

**TU München · Cyber-Physical Systems & Robotics · SS 2026 · Team 16**

---

## 1. Motivation

Urban and peri-urban air quality is a growing public-health concern, yet ground-based monitoring networks are sparse and expensive. Balloon sondes and manned aircraft are impractical for frequent, low-altitude surveys. Small fixed-wing UAVs offer a compelling middle ground: they are cheap, silent, energy-efficient, and can fly repeatable transects at altitudes from 30 m to 200 m AGL — exactly the breathing-zone-to-boundary-layer range that matters most for human exposure and atmospheric modelling.

AirTUM turns a hobbyist 3D-printed glider into a **calibrated, autonomous atmospheric sensor platform**, demonstrating the full cyber-physical systems engineering cycle: mechanical design, embedded firmware, autonomous control, wireless telemetry, and data science.

---

## 2. Project Goals

| Priority | Goal |
|---|---|
| P0 | Fly the Flightory Lark autonomously with ArduPlane (stabilised + auto modes) |
| P0 | Collect geo-tagged PM2.5, CO₂, VOC, T/RH data during flight |
| P1 | Transmit live sensor readings to ground station via MAVLink |
| P1 | Post-process flight logs into geo-referenced pollution maps |
| P2 | Compare measurements at different altitudes (vertical profiling) |
| P2 | Validate sensor readings against a reference ground station |

---

## 3. Airframe Choice — Why the Flightory Lark?

The **Flightory Lark** is an open-source, 3D-printable flying-wing / conventional-layout fixed-wing design with the following properties that make it ideal for this project:

- **Conventional tractor layout** with a distinct nose section — easy to modify for a sensor bay without affecting aerodynamics
- **LW-PLA construction** — very low structural weight (~180 g printed airframe), leaving ample payload margin
- **~1 m wingspan** — large enough for stable flight in light wind, small enough to transport and hand-launch
- **Open STL files** — the nose can be redesigned in CAD and reprinted without buying new parts
- **Active community** — build logs, ArduPilot parameter sets, and troubleshooting resources available

### Alternatives Considered

| Airframe | Pros | Cons | Decision |
|---|---|---|---|
| Flightory Lark | Open STL, conventional nose, good docs | Moderate speed (~14 m/s cruise) | ✅ **Selected** |
| Flightory Mini Plank | Lighter, simpler | Flying wing — no nose for sensors | ❌ |
| Skywalker X8 | Large payload bay | Expensive, heavy, not 3D-printable | ❌ |
| Custom design | Full freedom | Too time-consuming for semester project | ❌ |

---

## 4. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        AirTUM UAV                           │
│                                                             │
│  ┌──────────────┐    I²C/UART    ┌─────────────────────┐   │
│  │  Sensor Bay  │ ─────────────► │  Payload MCU        │   │
│  │  (nose)      │                │  Seeed XIAO ESP32-S3│   │
│  │  SPS30       │                │  - reads all sensors│   │
│  │  SCD41       │                │  - timestamps w/ GPS│   │
│  │  BME688      │                │  - MAVLink encode   │   │
│  │  SGP41       │                └──────────┬──────────┘   │
│  └──────────────┘                           │ UART          │
│                                             ▼               │
│                                  ┌──────────────────────┐  │
│                                  │  SpeedyBee F405 Wing │  │
│                                  │  ArduPlane           │  │
│                                  │  - flight control    │  │
│                                  │  - GPS fusion        │  │
│                                  │  - MAVLink router    │  │
│                                  │  - microSD logging   │  │
│                                  └──────┬───────────────┘  │
│                                         │ CRSF              │
│                                         ▼                   │
│                                  ┌──────────────┐          │
│                                  │  ELRS RX     │          │
│                                  └──────────────┘          │
└─────────────────────────────────────────────────────────────┘
                          ▲ RF (868/915 MHz MAVLink telemetry)
                          │ RF (2.4 GHz ELRS RC link)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                     Ground Station                          │
│  Mission Planner / QGroundControl                           │
│  - live sensor overlay on map                               │
│  - waypoint upload                                          │
│  - telemetry logging                                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 5. Sensor Selection Rationale

### 5.1 Particulate Matter — Sensirion SPS30

**Why SPS30?**
- Laser scattering with size-binned output (PM1.0, PM2.5, PM4, PM10)
- Compact (41×41×12 mm), self-cleaning fan
- I²C or UART, 5 V supply, well-supported Arduino/Python libraries
- Widely used in academic air-quality studies → comparable data

**Alternatives:**
- Plantower PMS5003: cheaper but larger, less accurate at low concentrations
- Alphasense OPC-N3: more accurate but 10× more expensive and heavier

### 5.2 CO₂ — Sensirion SCD41

**Why SCD41?**
- Photoacoustic NDIR — no warm-up lamp, very low power (3.2 mA avg)
- Integrated T/RH compensation
- Tiny (2.5×2.5 mm LGA) — fits in tight nose bay
- ±40 ppm accuracy sufficient for urban/rural gradient detection

**Alternatives:**
- MH-Z19C: NDIR, cheap, but large (33×20×9 mm) and power-hungry
- SCD30: older, larger, higher power

### 5.3 Pressure / Temperature / Humidity / VOC — Bosch BME688

**Why BME688?**
- 4-in-1: pressure (for altitude cross-check), T, RH, gas/VOC
- Tiny (3×3 mm LGA), I²C, 3.3 V
- Bosch AI library (BSEC2) provides calibrated VOC index

### 5.4 VOC + NOx Index — Sensirion SGP41

**Why SGP41?**
- Dedicated MOX sensor for VOC and NOx index
- Complements BME688 gas channel with a second independent measurement
- I²C, 3.3 V, very small

> **Note:** The BME688 and SGP41 together provide redundant VOC measurements, which is valuable for cross-validation in a research context.

---

## 6. Autopilot — ArduPlane on SpeedyBee F405 Wing

### Why ArduPlane?

- Mature, battle-tested fixed-wing autopilot with thousands of flight hours documented
- Native MAVLink support → easy integration of custom sensor payloads via `NAMED_VALUE_FLOAT` and `DATA16`/`DATA32` messages
- TECS (Total Energy Control System) for precise airspeed + altitude hold
- Full autonomous mission support (waypoints, loiter, survey patterns)
- Active development and large community

### Why SpeedyBee F405 Wing?

- Purpose-built for fixed-wing ArduPlane: 6 servo outputs, dedicated UART for GPS, onboard OSD
- Integrated BEC (5 V/3 A) to power payload MCU and sensors
- Compact form factor fits in Lark fuselage
- Well-documented ArduPlane configuration

### Flight Modes Used

| Mode | Purpose |
|---|---|
| `MANUAL` | Initial trim, emergency override |
| `FBWA` (Fly-By-Wire A) | Stabilised manual flight for testing |
| `AUTO` | Autonomous waypoint mission |
| `LOITER` | Station-keeping for vertical profiling |
| `RTL` | Return-to-launch on link loss |

---

## 7. Nose Modification Design

The stock Lark nose is a simple aerodynamic fairing. We replace it with a **sensor-bay nose** that:

1. **Maintains the same external aerodynamic profile** (same length, same cross-section at the fuselage join) to avoid re-trimming the aircraft
2. **Provides ram-air inlet ports** on the sides (not the front stagnation point) to sample ambient air without dynamic pressure artefacts
3. **Houses the sensor stack** on a removable 3D-printed tray secured with M2 screws
4. **Routes cables** through a channel to the FC bay behind the firewall
5. **Is printable in two halves** (left/right split) for easy assembly and sensor access

See [`docs/nose_modification.md`](docs/nose_modification.md) for full design details and print settings.

---

## 8. Data Collection Strategy

### Survey Mission Types

**Type A — Area Survey (Lawnmower)**
- Grid of parallel transects at constant altitude (e.g. 80 m AGL)
- 200 m line spacing, 1 km × 1 km area
- ~15 min flight time
- Use case: horizontal pollution mapping

**Type B — Vertical Profile**
- Loiter circles at 30, 60, 90, 120, 150 m AGL
- 3 min per altitude level
- Use case: boundary-layer structure, inversion detection

**Type C — Point-to-Point Transect**
- Fly between two reference points (e.g. upwind/downwind of a source)
- Use case: source attribution

### Sampling Rate

- Sensor MCU polls all sensors at **1 Hz** (limited by SPS30 measurement interval)
- GPS position logged at **5 Hz** on FC
- MAVLink `NAMED_VALUE_FLOAT` injected at 1 Hz → logged in `.bin` flight log

---

## 9. Ground Station & Post-Processing

### Live Telemetry

Mission Planner displays custom MAVLink values in the HUD and logs them alongside flight data. A custom Mission Planner plugin (or MAVProxy module) can overlay sensor values on the map in real time.

### Post-Processing Pipeline

```
flight.bin  →  pymavlink parse  →  pandas DataFrame
                                         │
                              ┌──────────┴──────────┐
                              │                     │
                         time-series            GPS merge
                           plots                    │
                                             folium heatmap
                                             (HTML export)
```

Scripts in `payload/scripts/`:
- `parse_log.py` — converts `.bin` to `.csv` with all sensor channels
- `plot_timeseries.py` — matplotlib time-series of all channels
- `heatmap.py` — folium interactive map with PM2.5 colour overlay
- `vertical_profile.py` — altitude-binned concentration plots

---

## 10. Recommendations & Best Practices

### Mechanical

- **Print the nose bay in PETG**, not LW-PLA — the sensor tray needs dimensional stability and the nose takes handling stress
- **Use silicone grommets** on all cable pass-throughs to prevent chafing
- **Add a foam gasket** between the two nose halves to prevent direct sunlight from heating the T/RH sensor (solar radiation error)
- **Drill 4× 3 mm inlet holes** at 90° spacing on the nose sides, covered with fine stainless mesh to keep insects out of the SPS30

### Electronics

- **Separate the sensor 3.3 V rail** from the FC 3.3 V rail using a small LDO (e.g. AMS1117-3.3) — sensor current spikes can reset the FC
- **Add a 100 µF electrolytic + 100 nF ceramic** decoupling cap on the SPS30 5 V line — the fan motor causes voltage spikes
- **Shield the GPS antenna** from the SPS30 laser with a small piece of copper tape — laser EMI can affect GPS SNR

### Software / ArduPlane

- Set `LOG_DISARMED = 1` to capture sensor warm-up data before takeoff
- Use `SERIAL2_PROTOCOL = 2` (MAVLink2) for the payload UART — enables `NAMED_VALUE_FLOAT` injection
- Enable `ARSPD_USE = 0` initially (no airspeed sensor) and tune with `TECS_PITCH_MAX/MIN`
- Set `FS_SHORT_ACTN = 0` (continue mission on short RC loss) for long-range surveys

### Safety

- Always perform a bench test of all sensors before flight
- Verify MAVLink sensor data appears in Mission Planner before arming
- Set a geofence around the flight area in Mission Planner
- Carry a spare nose bay assembly — the nose is the most fragile part on landing

---

## 11. Project Timeline

| Week | Milestone |
|---|---|
| 1–2 | Print airframe, assemble mechanics |
| 3 | Wire electronics, bench-test FC + GPS |
| 4 | First manual flight (FBWA), trim aircraft |
| 5 | Integrate sensor payload, bench-test all sensors |
| 6 | First autonomous flight (AUTO mode, simple waypoints) |
| 7 | Full sensor payload flight, validate data |
| 8 | Survey mission, post-processing, heatmaps |
| 9 | Vertical profiling mission |
| 10 | Data analysis, report writing |
| 11–12 | Final presentation, demo flight |

---

## 12. Expected Outcomes

1. A flying, autonomous UAV platform with integrated air-quality sensor payload
2. Geo-tagged datasets of PM2.5, CO₂, VOC, T/RH at multiple altitudes
3. Interactive pollution heatmaps of the survey area
4. Comparison of UAV measurements with ground-truth reference data
5. Open-source hardware design (modified nose STL) and firmware published in this repository
