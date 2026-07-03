# AirTUM — System Architecture

---

## System Block Diagram

```
┌─────────────────────────────────────────────────────────────┐
│  NOSE BAY                          FUSELAGE                 │
│                                                             │
│  SPS30  (5V, UART) ──┐             AtomRC F405-NAVI         │
│  SCD41  (3.3V, I²C)──┤             (ArduPlane)              │
│  BME680 (3.3V, I²C)──┼─► XIAO ──UART2──► FC ──UART4──► SiK │
│  SGP41  (3.3V, I²C)──┘  ESP32-S3          │                 │
│                                           ├─UART1──► GPS    │
│                                           ├─UART3──► ELRS RX│
│                                           ├─S1──► Aileron   │
│                                           ├─S2──► Elevator  │
│                                           ├─S3──► Rudder    │
│                                           └─S4──► ESC──► Motor
└─────────────────────────────────────────────────────────────┘
         │ SiK 915 MHz (MAVLink telemetry)
         │ ELRS 2.4 GHz (RC control)
         ▼
  Ground Station
  Mission Planner + SiK USB radio
```

---

## Power Distribution

```
4S LiPo (14.8 V)
  ├──► ESC ──► Motor
  │     └──► 5V BEC ──► FC (5V pad)
  │                      ├──► GPS
  │                      ├──► ELRS RX
  │                      ├──► SPS30 (5V direct)
  │                      └──► Payload MCU (5V in)
  │                                └──► AMS1117-3.3 LDO
  │                                          └──► SCD41, BME680, SGP41
  └──► FC (VBAT pad — voltage monitoring)
```

> ⚠️ Add **100 µF + 100 nF** decoupling caps at the SPS30 5V/GND pins — the fan motor causes voltage spikes.
> Use a dedicated **AMS1117-3.3 LDO** for the 3.3 V sensor rail — do not share the FC's 3.3 V output.

---

> **Note (2026-07-04):** "BME680" below has been corrected to **BME680** throughout this file — the part on hand is a BME680. See this file's Change Log (bottom) for why.

## FC UART Assignments

| UART | Protocol | Baud | Device |
|---|---|---|---|
| UART1 | GPS (UBX) | 115200 | Matek M10Q-5883 |
| UART2 | MAVLink2 | 115200 | Payload MCU (XIAO ESP32-S3) |
| UART3 | CRSF | 420000 | ExpressLRS RX |
| UART4 | MAVLink1 | 57600 | SiK telemetry radio |

ArduPlane parameters:
```ini
SERIAL1_PROTOCOL = 5    # GPS
SERIAL2_PROTOCOL = 2    # MAVLink2 (payload MCU)
SERIAL3_PROTOCOL = 23   # RCIN / CRSF
SERIAL4_PROTOCOL = 1    # MAVLink1 (SiK radio)
```

---

## Payload MCU Wiring

### I²C Bus (GPIO8 = SDA, GPIO9 = SCL — 4.7 kΩ pull-ups to 3.3 V)

| Sensor | I²C Address |
|---|---|
| SCD41 | 0x62 |
| BME680 | 0x76 |
| SGP41 | 0x59 |

### SPS30 UART (UART mode — SEL pin left unconnected)

> **Correction (2026-07-04):** SEL→GND does not select UART — per the official Sensirion SPS30 datasheet, SEL→GND selects **I²C mode**. Grounding SEL here was backwards and would silently put the sensor into I²C mode while these UART RX/TX lines are wired, causing communication failures. For UART mode, leave SEL unconnected (internal pull-up defaults to UART) — do not tie it to GND. Reason logged in this file's Change Log (bottom) and in the commit message.

```
SPS30 pin 1 (VDD)  → 5V
SPS30 pin 2 (RX)   → ESP32-S3 GPIO43 (TX)
SPS30 pin 3 (TX)   → ESP32-S3 GPIO44 (RX)
SPS30 pin 4 (SEL)  → Not connected (leave floating for UART mode)
SPS30 pin 5 (GND)  → GND
```

---

## MAVLink Sensor Messages

The payload MCU sends one `NAMED_VALUE_FLOAT` per sensor channel at 1 Hz. These are logged in the `.bin` flight log as `NVAL` messages and visible in Mission Planner under **Status → Named Values**.

| Name | Sensor | Unit |
|---|---|---|
| `PM1_0` | SPS30 | µg/m³ |
| `PM2_5` | SPS30 | µg/m³ |
| `PM10` | SPS30 | µg/m³ |
| `CO2_PPM` | SCD41 | ppm |
| `TEMP_C` | SCD41 | °C |
| `RH_PCT` | SCD41 | % |
| `PRESSURE` | BME680 | hPa |
| `VOC_IDX` | SGP41 | 0–500 index |
| `NOX_IDX` | SGP41 | 0–500 index |

---

## ArduPlane Key Parameters

Full parameter file: [`firmware/ardupilot_params/airtum_lark_v1.param`](../firmware/ardupilot_params/airtum_lark_v1.param)

| Parameter | Value | Notes |
|---|---|---|
| `ARSPD_USE` | 0 | No pitot tube fitted |
| `ARSPD_FBW_MIN` | 13 | m/s (~47 km/h — stall margin) |
| `ARSPD_FBW_MAX` | 20 | m/s (~72 km/h) |
| `TECS_CRUISE_SPD` | 15 | m/s (~54 km/h — mid of 50–60 km/h range per manual) |
| `WP_LOITER_RAD` | 40 | m |
| `FS_LONG_ACTN` | 1 | RTL on RC loss |
| `FS_BATT_VOLTAGE` | 14.0 | V (4S cutoff) |
| `LOG_DISARMED` | 1 | Capture sensor warm-up |

---

## Payload MCU Firmware Logic

```
setup()
  init I²C (SDA=8, SCL=9)
  init Serial1 (SPS30 UART)
  init Serial0 (MAVLink TX to FC, 115200)
  begin SPS30, SCD41, BME680, SGP41

loop() — 1 Hz ticker
  read SPS30  → pm1, pm2_5, pm4, pm10
  read SCD41  → co2, temp, rh
  read BME680 → pressure, voc_idx
  read SGP41  → voc_idx2, nox_idx
  send MAVLink NAMED_VALUE_FLOAT × 9
  send MAVLink HEARTBEAT (MAV_TYPE_ONBOARD_CONTROLLER)
```

Firmware source: [`payload/firmware/src/main.cpp`](../payload/firmware/src/main.cpp)

---

## Ground Station Setup

1. Install **Mission Planner** (Windows) or **QGroundControl** (cross-platform)
2. Install Python deps: `pip install -r payload/scripts/requirements.txt`
3. Connect SiK radio USB → Mission Planner → COM port, 57600 baud
4. Verify `NVAL` messages appear in **Status** tab before arming

---

## Weight Budget

> ⚠️ **FLAGGED FOR TEAM REVIEW (2026-07-04):** Recomputed for the Raspberry Pi 5, which replaces the XIAO ESP32-S3 as companion computer (confirmed — the Pi 5 was gifted by the university; see `PI5_SENSOR_SETUP_SESSION.md`). Figures below use published component specs, not a physical scale: Pi 5 board 46 g ([raspberrypi.com](https://www.raspberrypi.com/products/raspberry-pi-5/)), UBEC ~15 g (typical 5V/5A UBEC range 12–18 g, exact model TBD). The old "~47 g" sensor-payload figure was never itemized in this doc; ~6 g of it is assumed to have been the XIAO board, leaving ~41 g sensors-only — this split is an estimate, not a measurement. Margin to the 900 g MTOW cap shrinks from ~164 g to ~109 g. **Weigh the actual Pi 5 + UBEC + cabling before final assembly** to confirm this holds. Full reasoning in this file's Change Log (bottom) and in the commit message.

| Component | g |
|---|---|
| Printed airframe (LW-PLA) | ~180 |
| Carbon spars + boom | ~45 |
| AtomRC F405-NAVI | ~15 |
| Matek M10Q GPS | ~12 |
| T-Motor F90 + 7" prop | ~65 |
| BLHeli-S 40A ESC | ~18 |
| 3× EMAX ES08MA II servos | ~36 |
| ELRS RX | ~3 |
| SiK radio (airside) | ~15 |
| 4S LiPo 5000 mAh | ~280 |
| Sensor payload (SPS30, SCD41, BME680, SGP41 — nose bay, estimate) | ~41 |
| Raspberry Pi 5 (board only, no case/SD) | ~46 |
| UBEC 5V/5A (Pi power) | ~15 |
| Misc wiring + connectors | ~20 |
| **TOTAL** | **~791 g** |

> Lark manual AUW range: **1100–3000 g**. Our ~791 g build (recomputed for Pi 5; was ~736 g with the XIAO) is still lightly loaded — good performance and endurance. A larger Li-Ion pack can be added up to ~1300 g without issue. For EU Open Category A1/A3, MTOW must stay below 900 g with the current battery — margin is now ~109 g, down from ~164 g. ⚠️ Pending physical weigh-in.

Target MTOW ≤ 900 g (Open Category A1/A3). ⚠️ Pending Pi 5 physical weigh-in — see flag above.

---

## Change Log

- **2026-07-04** — SPS30 SEL pin: corrected the wiring instruction from "SEL→GND selects UART" (wrong) to "SEL unconnected = UART, SEL→GND = I²C," per the official Sensirion datasheet. This was the root cause of the I2C/UART latch-up bug hit during Pi 5 bring-up (see `PI5_SENSOR_SETUP_SESSION.md`).
- **2026-07-04** — Weight budget: recomputed for the Raspberry Pi 5 (replaces the XIAO ESP32-S3 — confirmed decision, Pi 5 was gifted by the university). Uses published specs (Pi 5 = 46 g, UBEC ≈ 15 g), not a physical measurement — flagged pending an actual weigh-in.
- **2026-07-04** — Sensor rename: BME688 → **BME680** throughout this file. The part actually on hand is a BME680, not a BME688. Unclear whether "BME688" was a documentation typo from the start or a different part was ordered/received than what's in the BOM — flagged for the hardware team to confirm against the physical part and purchase receipt. Also flagged: `payload/firmware/src/main.cpp` currently includes `bsec2.h` (Bosch's BSEC2 library), which targets the BME688's AI-enabled gas index specifically — if the part is confirmed BME680, this library is likely wrong and firmware would need the BSEC1/BME68x driver instead. Firmware itself not changed here — its fate is still pending team consult per the Pi 5 architecture decision.
