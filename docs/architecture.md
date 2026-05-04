# AirTUM — System Architecture

---

## System Block Diagram

```
┌─────────────────────────────────────────────────────────────┐
│  NOSE BAY                          FUSELAGE                 │
│                                                             │
│  SPS30  (5V, UART) ──┐             SpeedyBee F405 Wing      │
│  SCD41  (3.3V, I²C)──┤             (ArduPlane)              │
│  BME688 (3.3V, I²C)──┼─► XIAO ──UART2──► FC ──UART4──► SiK │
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
  │                                          └──► SCD41, BME688, SGP41
  └──► FC (VBAT pad — voltage monitoring)
```

> ⚠️ Add **100 µF + 100 nF** decoupling caps at the SPS30 5V/GND pins — the fan motor causes voltage spikes.
> Use a dedicated **AMS1117-3.3 LDO** for the 3.3 V sensor rail — do not share the FC's 3.3 V output.

---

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
| BME688 | 0x76 |
| SGP41 | 0x59 |

### SPS30 UART (UART mode — SEL pin to GND)

```
SPS30 pin 1 (VDD)  → 5V
SPS30 pin 2 (RX)   → ESP32-S3 GPIO43 (TX)
SPS30 pin 3 (TX)   → ESP32-S3 GPIO44 (RX)
SPS30 pin 4 (SEL)  → GND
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
| `PRESSURE` | BME688 | hPa |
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
  begin SPS30, SCD41, BME688, SGP41

loop() — 1 Hz ticker
  read SPS30  → pm1, pm2_5, pm4, pm10
  read SCD41  → co2, temp, rh
  read BME688 → pressure, voc_idx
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

| Component | g |
|---|---|
| Printed airframe (LW-PLA) | ~180 |
| Carbon spars + boom | ~45 |
| SpeedyBee F405 Wing | ~15 |
| Matek M10Q GPS | ~12 |
| T-Motor F90 + 7" prop | ~65 |
| BLHeli-S 40A ESC | ~18 |
| 3× EMAX ES08MA II servos | ~36 |
| ELRS RX | ~3 |
| SiK radio (airside) | ~15 |
| 4S LiPo 5000 mAh | ~280 |
| Sensor payload (nose bay total) | ~47 |
| Misc wiring + connectors | ~20 |
| **TOTAL** | **~736 g** |

> Lark manual AUW range: **1100–3000 g**. Our ~736 g build is lightly loaded — good performance and endurance. A larger Li-Ion pack can be added up to ~1300 g without issue. For EU Open Category A1/A3, MTOW must stay below 900 g with the current battery. ✅

Target MTOW ≤ 900 g (Open Category A1/A3). ✅
