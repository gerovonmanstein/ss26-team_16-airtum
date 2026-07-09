# AirTUM — System Architecture

---

## System Block Diagram

> **Note (2026-07-09):** Diagram updated for the ELRS MAVLink mode decision — the SiK 915 MHz
> radio is dropped; RC control **and** MAVLink telemetry share the single ELRS 2.4 GHz link.
> The XIAO ESP32-S3 was already replaced by the Raspberry Pi 5 (see 2026-07-04 entries).
> Reasoning in this file's Change Log (bottom) and in `docs/drone-telemetry-&-drone-to-ground-comms.md`.

```
┌─────────────────────────────────────────────────────────────┐
│  NOSE BAY                          FUSELAGE                 │
│                                                             │
│  SPS30  (5V, I²C) ───┐             AtomRC F405-NAVI         │
│  Geiger (3.3V, GPIO)─┤             (ArduPlane)              │
│  SCD41  (3.3V, I²C)──┼─► Raspberry ──UART2──► FC            │
│  BME680 (3.3V, I²C)──┤   Pi 5 (MAVLink2)  │                 │
│  SGP41  (3.3V, I²C)──┘                    ├─UART1──► GPS    │
│                                           ├─UART3◄─► ELRS RX│
│                                           │   (MAVLink mode)│
│                                           ├─S1──► Aileron   │
│                                           ├─S2──► Elevator  │
│                                           ├─S3──► Rudder    │
│                                           └─S4──► ESC──► Motor
└─────────────────────────────────────────────────────────────┘
         │ ELRS 2.4 GHz — ONE shared link:
         │   uplink: RC control (Boxer sticks) + GCS commands
         │   downlink: full MAVLink telemetry incl. Pi 5 sensor data
         ▼
  Radiomaster Boxer ELRS (ground)
         │ TX Backpack WiFi (UDP 14550)
         ▼
  Ground laptop — MAVProxy fan-out → Mission Planner + custom
  visualizers (see ground_station/README.md)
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

> **Note (2026-07-09):** UART3 switched from CRSF to **ELRS MAVLink mode** and UART4 freed
> (SiK radio dropped) — see Change Log (bottom).

| UART | Protocol | Baud | Device |
|---|---|---|---|
| UART1 | GPS (UBX) | 115200 | Matek M10Q-5883 |
| UART2 | MAVLink2 | 115200 | Companion computer (Raspberry Pi 5, GPIO14/15) — 921600 recommended by ArduPilot Pi docs, change pending team sign-off |
| UART3 | MAVLink2 | 460800 | ExpressLRS RX (Radiomaster RP1 V2 Nano) in MAVLink mode — RC control + telemetry on one link |
| UART4 | — | — | Free (was SiK telemetry radio — dropped 2026-07-09) |

ArduPlane parameters (full file: [`firmware/ardupilot_params/airtum_lark_v1.param`](../firmware/ardupilot_params/airtum_lark_v1.param)):
```ini
SERIAL1_PROTOCOL = 5    # GPS
SERIAL2_PROTOCOL = 2    # MAVLink2 (Raspberry Pi 5)
SERIAL3_PROTOCOL = 2    # MAVLink2 (ELRS RX in MAVLink mode; was 23/CRSF)
SERIAL3_BAUD     = 460  # 460800, fixed rate for ELRS MAVLink
SERIAL4_PROTOCOL = -1   # free (was 1/SiK)
RSSI_TYPE        = 5    # link quality via MAVLink
# plus SR3_* stream rates — see the .param file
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

The companion computer (Raspberry Pi 5, `payload/sensors/mavlink_bridge.py`) sends one `NAMED_VALUE_FLOAT` per sensor channel at 1 Hz. These are logged in the `.bin` flight log as `NVAL` messages, visible in Mission Planner under **Status → Named Values**, and — since the ELRS MAVLink mode decision (2026-07-09) — forwarded live to the ground laptop over the shared RC/telemetry link.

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
| `GEIGER_CPM` | Gravity Geiger counter | counts/min (⚠️ not yet dose-calibrated — tube model unconfirmed, see `PI5_SENSOR_SETUP_SESSION.md`) |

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

> **Note (2026-07-09):** Rewritten for ELRS MAVLink mode — no SiK radio, no USB cable to the
> laptop. Full field guide with firmware steps and verification checklist: [`ground_station/README.md`](../ground_station/README.md).

1. Install **Mission Planner** (Windows) or **QGroundControl** (cross-platform)
2. On the Boxer's ELRS Lua script: `Link Mode = MAVLink`, then `Backpack → Telemetry → WiFi`
3. Connect the laptop to the `ExpressLRS TX Backpack XXXXXX` WiFi AP (password `expresslrs`)
4. Run the fan-out: `ground_station/start_telemetry.sh` (or `.bat`) — MAVProxy binds UDP 14550
   and mirrors to 14551 (Mission Planner) and 14552 (custom visualizers / `live_csv_adapter.py`)
5. Mission Planner → UDP → port 14551 → Connect
6. Verify `NVAL` messages appear in **Status** tab (Named Values) before arming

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
| ELRS RX (Radiomaster RP1 V2 Nano) | ~3 |
| 4S LiPo 5000 mAh | ~280 |
| Sensor payload (SPS30, SCD41, BME680, SGP41 — nose bay, estimate) | ~41 |
| Raspberry Pi 5 (board only, no case/SD) | ~46 |
| UBEC 5V/5A (Pi power) | ~15 |
| Misc wiring + connectors | ~20 |
| **TOTAL** | **~776 g** |

> Lark manual AUW range: **1100–3000 g**. Our ~776 g build (recomputed 2026-07-09: the ~15 g airside SiK radio was removed with the ELRS-MAVLink-mode decision; was ~791 g, and ~736 g with the XIAO) is still lightly loaded — good performance and endurance. A larger Li-Ion pack can be added up to ~1300 g without issue. For EU Open Category A1/A3, MTOW must stay below 900 g with the current battery — margin is now ~124 g. ⚠️ Pending physical weigh-in.

Target MTOW ≤ 900 g (Open Category A1/A3). ⚠️ Pending Pi 5 physical weigh-in — see flag above.

---

## Change Log

- **2026-07-09** — ELRS MAVLink mode adopted; SiK radio dropped. The Radiomaster Boxer ELRS and RP1 V2 Nano (both now received) run ExpressLRS ≥3.5 "MAVLink mode", which carries RC control **and** full bidirectional MAVLink telemetry over the single 2.4 GHz link — verified against the official ExpressLRS docs (expresslrs.org/software/mavlink) and the ArduPilot wiki (common-tbs-rc). This makes the separate SiK 915 MHz radio redundant; it also would have been the wrong part — 915 MHz is a US ISM band, not license-free in Germany (EU SiK variants are 433/868 MHz). Diagram, UART table, Ground Station section and weight budget (−15 g airside → ~776 g, margin ~124 g) updated accordingly; UART4 is now free. Constraint notes: telemetry ratio locked 1:2 in MAVLink mode, EU-LBT firmware ≤100 mW EIRP (the earlier "100–250 mW" suggestion is not legal in Germany above 100 mW). Ground-side setup and code live in the new `ground_station/`; Pi-side MAVLink injection in `payload/sensors/mavlink_bridge.py`.
- **2026-07-04** — SPS30 SEL pin: corrected the wiring instruction from "SEL→GND selects UART" (wrong) to "SEL unconnected = UART, SEL→GND = I²C," per the official Sensirion datasheet. This was the root cause of the I2C/UART latch-up bug hit during Pi 5 bring-up (see `PI5_SENSOR_SETUP_SESSION.md`).
- **2026-07-04** — Weight budget: recomputed for the Raspberry Pi 5 (replaces the XIAO ESP32-S3 — confirmed decision, Pi 5 was gifted by the university). Uses published specs (Pi 5 = 46 g, UBEC ≈ 15 g), not a physical measurement — flagged pending an actual weigh-in.
- **2026-07-04** — Sensor rename: BME688 → **BME680** throughout this file. The part actually on hand is a BME680, not a BME688. Unclear whether "BME688" was a documentation typo from the start or a different part was ordered/received than what's in the BOM — flagged for the hardware team to confirm against the physical part and purchase receipt. Also flagged: `payload/firmware/src/main.cpp` currently includes `bsec2.h` (Bosch's BSEC2 library), which targets the BME688's AI-enabled gas index specifically — if the part is confirmed BME680, this library is likely wrong and firmware would need the BSEC1/BME68x driver instead. Firmware itself not changed here — its fate is still pending team consult per the Pi 5 architecture decision.
