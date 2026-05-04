# AirTUM — System Architecture

---

## 1. Block Diagram

```
                        ┌─────────────────────────────────────────────────────┐
                        │                  AirTUM Airframe                    │
                        │                                                     │
  ┌─────────────────────┤  NOSE BAY                                           │
  │  Sensor Stack       │                                                     │
  │  ─────────────      │                                                     │
  │  SPS30  (5V, UART)  │                                                     │
  │  SCD41  (3.3V, I²C) │                                                     │
  │  BME688 (3.3V, I²C) │                                                     │
  │  SGP41  (3.3V, I²C) │                                                     │
  │         │           │                                                     │
  │         ▼           │  FUSELAGE                                           │
  │  ┌─────────────┐    │  ┌──────────────────────────────────────────────┐  │
  │  │ Payload MCU │    │  │  SpeedyBee F405 Wing (ArduPlane)             │  │
  │  │ XIAO ESP32  │────┼──►  UART2 (MAVLink2, 115200)                   │  │
  │  │ -S3         │    │  │  UART1 → Matek M10Q GPS                      │  │
  │  └─────────────┘    │  │  UART3 → ELRS RX (CRSF)                     │  │
  └─────────────────────┤  │  UART4 → (spare / telemetry radio)           │  │
                        │  │  S1 → Aileron servo (EMAX ES08MA II)         │  │
                        │  │  S2 → Elevator servo (EMAX ES08MA II)        │  │
                        │  │  S3 → Rudder servo (EMAX ES08MA II)          │  │
                        │  │  S4 → ESC (BLHeli-S 40A)                     │  │
                        │  │  5V BEC → Payload MCU, GPS, RX               │  │
                        │  └──────────────────────────────────────────────┘  │
                        │                                                     │
                        │  BATTERY BAY                                        │
                        │  4S LiPo 5000 mAh                                  │
                        │  → FC (via XT30)                                   │
                        │  → ESC (via XT30)                                  │
                        │                                                     │
                        │  MOTOR MOUNT (nose)                                 │
                        │  T-Motor F90 2806.5 1300KV                         │
                        │  7-inch prop                                        │
                        └─────────────────────────────────────────────────────┘
                                          │
                          ┌───────────────┴───────────────┐
                          │ 2.4 GHz ELRS (RC control)     │
                          │ 868/915 MHz MAVLink telemetry  │
                          └───────────────┬───────────────┘
                                          │
                        ┌─────────────────▼───────────────────┐
                        │         Ground Station              │
                        │  Mission Planner / QGroundControl   │
                        │  ELRS TX module (RC)                │
                        │  SiK telemetry radio (MAVLink)      │
                        └─────────────────────────────────────┘
```

---

## 2. Wiring Diagram (Detailed)

### 2.1 Power Distribution

```
4S LiPo (14.8 V nominal)
    │
    ├──► BLHeli-S 40A ESC ──► T-Motor F90 (3-phase)
    │         │
    │         └──► 5V/3A BEC ──► SpeedyBee F405 Wing (5V pad)
    │                                    │
    │                                    ├──► Matek M10Q GPS (5V)
    │                                    ├──► ELRS RX (5V)
    │                                    ├──► Payload MCU 5V in
    │                                    │         │
    │                                    │         └──► AMS1117-3.3 LDO
    │                                    │                   │
    │                                    │         ┌─────────┴──────────┐
    │                                    │         │  3.3V sensor rail  │
    │                                    │         │  SCD41, BME688,    │
    │                                    │         │  SGP41             │
    │                                    │         └────────────────────┘
    │                                    │
    │                                    └──► SPS30 5V (direct from BEC)
    │
    └──► SpeedyBee FC (VBAT pad, for voltage monitoring)
```

> ⚠️ **Important:** The SPS30 fan motor causes 5V rail spikes. Add 100 µF electrolytic + 100 nF ceramic capacitor directly at the SPS30 5V/GND pins.

### 2.2 FC UART Assignments

| UART | Protocol | Baud | Connected to |
|---|---|---|---|
| UART1 | GPS (NMEA/UBX) | 115200 | Matek M10Q-5883 |
| UART2 | MAVLink2 | 115200 | Payload MCU (XIAO ESP32-S3) |
| UART3 | CRSF | 420000 | ExpressLRS RX |
| UART4 | MAVLink1 | 57600 | SiK telemetry radio (optional) |

ArduPlane parameters:
```
SERIAL1_PROTOCOL = 5    # GPS
SERIAL2_PROTOCOL = 2    # MAVLink2
SERIAL3_PROTOCOL = 23   # RCIN (CRSF)
SERIAL4_PROTOCOL = 1    # MAVLink1 (telemetry radio)
```

### 2.3 Payload MCU I²C Bus

All I²C sensors share a single bus on the XIAO ESP32-S3:

```
ESP32-S3 GPIO8 (SDA) ──┬──► SCD41 SDA (addr 0x62)
                        ├──► BME688 SDA (addr 0x76)
                        └──► SGP41 SDA (addr 0x59)

ESP32-S3 GPIO9 (SCL) ──┬──► SCD41 SCL
                        ├──► BME688 SCL
                        └──► SGP41 SCL

4.7 kΩ pull-up resistors on SDA and SCL to 3.3V
```

### 2.4 SPS30 UART Connection

```
SPS30 Pin 1 (VDD 5V)  ──► 5V BEC rail
SPS30 Pin 2 (RX)      ──► ESP32-S3 GPIO43 (TX)
SPS30 Pin 3 (TX)      ──► ESP32-S3 GPIO44 (RX)
SPS30 Pin 4 (SEL)     ──► GND (selects UART mode)
SPS30 Pin 5 (GND)     ──► GND
```

---

## 3. ArduPlane Configuration

### 3.1 Recommended Parameter File

Save as `firmware/ardupilot_params/airtum_lark_v1.param`:

```ini
# --- Frame ---
FRAME_TYPE          = 2       # Standard fixed-wing

# --- Airspeed ---
ARSPD_USE           = 0       # No airspeed sensor (pitot not fitted)
ARSPD_FBW_MIN       = 11      # m/s minimum airspeed
ARSPD_FBW_MAX       = 22      # m/s maximum airspeed

# --- TECS ---
TECS_CRUISE_SPD     = 14      # m/s cruise speed
TECS_PITCH_MAX      = 20      # deg max pitch up
TECS_PITCH_MIN      = -15     # deg max pitch down
TECS_CLMB_MAX       = 5       # m/s max climb rate
TECS_SINK_MIN       = 2       # m/s min sink rate

# --- Navigation ---
WP_LOITER_RAD       = 40      # m loiter radius
WP_RADIUS           = 15      # m waypoint acceptance radius
NAVL1_PERIOD        = 17      # L1 navigation period

# --- Servos (check direction with SERVO_REVERSE) ---
SERVO1_FUNCTION     = 4       # Aileron
SERVO2_FUNCTION     = 19      # Elevator
SERVO3_FUNCTION     = 21      # Rudder
SERVO4_FUNCTION     = 70      # Throttle

# --- Failsafe ---
FS_SHORT_ACTN       = 0       # Continue mission on short RC loss
FS_LONG_ACTN        = 1       # RTL on long RC loss
FS_BATT_VOLTAGE     = 14.0    # V low battery threshold (4S)
FS_BATT_MAH         = 500     # mAh remaining failsafe

# --- Logging ---
LOG_DISARMED        = 1       # Log sensor warm-up data
LOG_BITMASK         = 176126  # Log IMU, GPS, RC, sensors

# --- MAVLink ---
SERIAL2_PROTOCOL    = 2       # MAVLink2 on UART2 (payload)
SERIAL2_BAUD        = 115     # 115200 baud
```

### 3.2 Sensor Data via MAVLink

The payload MCU sends `NAMED_VALUE_FLOAT` messages:

| MAVLink name | Sensor | Unit |
|---|---|---|
| `PM1_0` | SPS30 | µg/m³ |
| `PM2_5` | SPS30 | µg/m³ |
| `PM10` | SPS30 | µg/m³ |
| `CO2_PPM` | SCD41 | ppm |
| `TEMP_C` | SCD41 | °C |
| `RH_PCT` | SCD41 | % |
| `PRESSURE` | BME688 | hPa |
| `VOC_IDX` | BME688 / SGP41 | index |
| `NOX_IDX` | SGP41 | index |

These appear in Mission Planner under **Status → Named Values** and are logged in the `.bin` flight log under `NVAL` messages.

---

## 4. Payload MCU Firmware Architecture

```
┌─────────────────────────────────────────────────────────┐
│  XIAO ESP32-S3 Firmware (PlatformIO / Arduino)          │
│                                                         │
│  setup()                                                │
│    ├── init I²C (SDA=8, SCL=9)                         │
│    ├── init UART0 (MAVLink TX to FC, 115200)            │
│    ├── SPS30.begin(Serial1)                             │
│    ├── SCD41.begin(Wire)                                │
│    ├── BME688.begin(Wire)                               │
│    └── SGP41.begin(Wire)                                │
│                                                         │
│  loop() [1 Hz ticker]                                   │
│    ├── sps30.read() → pm1, pm2_5, pm4, pm10            │
│    ├── scd41.read() → co2, temp, rh                    │
│    ├── bme688.read() → pressure, voc_idx               │
│    ├── sgp41.read() → voc_idx2, nox_idx                │
│    └── mavlink_send_named_value_float() × 9            │
│                                                         │
│  Heartbeat [1 Hz]                                       │
│    └── mavlink_send_heartbeat(MAV_TYPE_ONBOARD_CONTROLLER)│
└─────────────────────────────────────────────────────────┘
```

---

## 5. Ground Station Setup

### Required Software

- **Mission Planner** (Windows) or **QGroundControl** (cross-platform)
- **Python 3.10+** with: `pymavlink`, `pandas`, `matplotlib`, `folium`, `numpy`
- **SiK radio drivers** (if using 915 MHz telemetry radio)

### Connection

1. Connect SiK telemetry radio to PC USB
2. Open Mission Planner → Connect (COM port, 57600 baud)
3. Navigate to **Status** tab → verify `NVAL` messages appear
4. For live map overlay: use the **Scripting** tab with `payload/scripts/mp_overlay.py`

---

## 6. Component Weight Budget

| Component | Weight (g) |
|---|---|
| Printed airframe (LW-PLA) | ~180 |
| Carbon spars + boom | ~45 |
| SpeedyBee F405 Wing | ~15 |
| Matek M10Q GPS | ~12 |
| T-Motor F90 + prop | ~65 |
| BLHeli-S 40A ESC | ~18 |
| 3× EMAX ES08MA II servos | ~36 |
| ELRS RX | ~3 |
| 4S LiPo 5000 mAh | ~280 |
| **Sensor payload (nose bay)** | |
| — SPS30 | 3.5 |
| — SCD41 | 0.1 |
| — BME688 | 0.1 |
| — SGP41 | 0.1 |
| — XIAO ESP32-S3 | 3.5 |
| — PCB + wiring + tray | ~15 |
| — Modified nose shell (PETG) | ~25 |
| Misc wiring, connectors | ~20 |
| **TOTAL** | **~722 g** |

> Target MTOW ≤ 900 g for Open Category A1/A3 operation. Budget is within limits.
