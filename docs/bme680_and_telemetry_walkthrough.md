# AirTUM — BME680 Hookup + Full Plane-to-Laptop Telemetry Walkthrough

Goal: wire the BME680 into the existing Pi 5 sensor payload, get its values into the CSV → MAVLink pipeline, and receive **everything** (sensor data + flight state) live on a laptop over the RadioMaster's TX-Backpack WiFi UDP link. Includes the exact pins, every config step, and the before-flight checklist.

The full chain this document sets up:

```
SPS30 ─┐(I2C 0x69)
BME680 ┼(I2C 0x76/0x77)──► Pi 5 ──► sensor_logger.py ──► CSV (~/sensor_data/log.csv)
Geiger ┘(GPIO24)                        │
                                        ▼
                              mavlink_bridge.py  (NAMED_VALUE_FLOAT @1Hz + HEARTBEAT + diag STATUSTEXT)
                                        │  UART /dev/serial0, 115200
                                        ▼
                          FC (ATOMRC F405 NAVI, ArduPlane) UART2 [SERIAL2_PROTOCOL=2]
                                        │  routes MAVLink automatically
                                        ▼
                          RP1 V2 Nano ELRS RX on FC UART3 [SERIAL3, 460800, MAVLink mode]
                                        │  2.4 GHz ELRS link (RC uplink + telemetry downlink, 1:2 ratio)
                                        ▼
                          RadioMaster Boxer (internal ELRS TX module)
                                        │  internal serial
                                        ▼
                          TX Backpack (ESP WiFi) ──► WiFi ──► UDP :14550 on the laptop
                                        │
                                        ▼
              MAVProxy fan-out ──► :14551 Mission Planner ──► :14552 live_csv_adapter.py / visualizers
```

Verified against the official ExpressLRS MAVLink docs (expresslrs.org/software/mavlink, checked 2026-07-16) and the repo's decided architecture (`docs/drone-telemetry-&-drone-to-ground-comms.md`, `ground_station/README.md`, `firmware/ardupilot_params/airtum_lark_v1.param`).

---

## Part 1 — Wire the BME680 to the Pi

The BME680 is a 3.3 V I²C device. It joins the **same I²C bus** the SPS30 already uses (I2C1 on GPIO2/3) — I²C is a bus, multiple devices share the two wires as long as their addresses differ (SPS30 = 0x69, BME680 = 0x76 or 0x77 — no conflict).

### Exact pins

| BME680 breakout pin | Raspberry Pi pin | Pi signal | Notes |
|---|---|---|---|
| VCC / VIN | **Pin 1** | 3.3 V | Pin 17 (3.3 V) is taken by the Geiger — pin 1 is the free one |
| GND | **Pin 14** | GND | Pins 6, 9, 20 are already used |
| SDA | **Pin 3** | GPIO2 / I2C1 SDA | **Shared** with SPS30 SDA |
| SCL | **Pin 5** | GPIO3 / I2C1 SCL | **Shared** with SPS30 SCL |
| SDO / ADDR (if the board has it) | GND | — | SDO→GND = address **0x76**; SDO→3.3 V (or Adafruit default) = **0x77**. Either works — software auto-detects — but 0x76 matches `diagnostic.py`'s default expectation |
| CS (if the board has it) | leave unconnected | — | Breakouts pull it up internally, which selects I²C mode |

⚠️ **Warnings**

- **Do NOT connect VCC to 5 V** unless your breakout explicitly has a voltage regulator (Adafruit/Pimoroni boards do; bare purple/blue GY-BME680 boards often do NOT and will be destroyed). 3.3 V on pin 1 is safe for every breakout — just use it.
- Pins 3 and 5 already have the SPS30 wires in them. To share the bus, either use a small breadboard / piece of perfboard as a junction, crimp both wires into one DuPont housing, or use a stacking header. Do not remove the SPS30 wires.
- Keep the BME680 away from the Pi's SoC and out of the propwash-heated airflow if possible — its temperature reading is the one you'll log as `TEMP_C`.
- The Pi has 1.8 kΩ hardware pull-ups on GPIO2/3, so extra pull-up resistors are **not** needed (and it's fine if the breakout has its own).

### How to identify which pin is which on YOUR breakout

Unlike the SPS30 (whose 5-pin JST connector is unlabeled — you need Table 4 of the Sensirion datasheet to know pin 1 = VDD … pin 5 = GND), **BME680 breakouts have the pin names printed directly on the PCB silkscreen** next to each hole/pin: `VCC`/`VIN`/`3V3`, `GND`, `SCL`/`SCK`, `SDA`/`SDI`, and possibly `SDO` and `CS`. Read the label on the board, match it to the table above — that's it. If the print is tiny, photograph it and zoom in.

Label decoding (SPI names appear on some boards): `VIN`=`VCC`, `SCK`=`SCL` (clock), `SDI`=`SDA` (data), `SDO`=address select (I²C), `CS`=leave unconnected for I²C.

Pinout references with photos:

- Adafruit BME680 pinouts (labeled photos of every pin): https://learn.adafruit.com/adafruit-bme680-humidity-temperature-barometic-pressure-voc-gas/pinouts
- Generic GY-BME680 / 6-pin Chinese boards, pin-by-pin: https://lastminuteengineers.com/bme680-gas-pressure-humidity-temperature-sensor-arduino-tutorial/
- Bosch's own BME680→Raspberry Pi wiring answer: https://community.bosch-sensortec.com/mems-sensors-forum-jrmujtaw/post/bme680-suggested-pin-connections-for-raspberry-pi-3-board-UIfNZ0tL6IVkB6I

Cross-check before powering: with the sensor unpowered, follow each wire from the Pi pin to the breakout hole and read its silkscreen label out loud. The only *dangerous* mistake is VCC→5 V on a regulator-less board or swapping VCC/GND; SDA↔SCL swapped just means "not detected", fix and retry.

### Verify the wiring

```bash
sudo apt install -y i2c-tools   # if not present
i2cdetect -y 1
```

You should now see **both** `69` (SPS30) and `76` (or `77`) in the grid. If `76`/`77` is missing: check VCC/GND first, then SDA/SCL swap (the two most common mistakes).

> Side note on the SPS30 SEL pin: your current wiring (SEL → pin 9 GND) is **correct** per the Sensirion datasheet — SEL grounded selects I²C, floating selects UART. The older note in the repo saying "do not ground SEL" was wrong and has been fixed. **Keep SEL grounded.**

---

## Part 2 — Read it: updated `sensor_logger.py`

`payload/sensors/sensor_logger.py` has been updated (2026-07-16) to read the BME680 alongside the SPS30 and Geiger. New CSV columns — named exactly what `mavlink_bridge.py` already expects, so the bridge picks them up with **zero changes**:

| CSV column | MAVLink name (bridge) | Meaning |
|---|---|---|
| `temp_c` | `TEMP_C` | Temperature, °C |
| `rh_pct` | `RH_PCT` | Relative humidity, % |
| `pressure_hpa` | `PRESSURE` | Barometric pressure, hPa |
| `gas_res_ohm` | `GAS_OHM` | Raw VOC gas resistance, Ω (lower ≈ more VOCs) |

A real **VOC index (0–500)** requires Bosch's proprietary BSEC blob — not worth the pain right now. We log raw gas resistance instead; `VOC_IDX` stays empty until/unless BSEC or an SGP41 arrives.

Other improvements over the version currently running on the Pi (`~/AIRTUM/pollution_sensors/sensor_logger.py`):

- **Persistent SPS30 connection** with `start_measurement` once at startup (your Pi copy's approach — proven), instead of reopening the bus every read (the previous repo copy's approach — reads can fail without a prior start).
- **Automatic sensor degradation**: if the BME680 (or SPS30) is missing/faulty, its columns are left empty and the logger keeps running — a broken aux sensor must never kill PM + Geiger logging mid-flight.
- **SPS30 auto-reconnect** after 5 consecutive read failures.
- **Appends** to the CSV (systemd restart doesn't wipe the flight's data) and uses the fixed path `~/sensor_data/log.csv` that `mavlink_bridge.py` tails.
- Rolling 60 s Geiger CPM (steadier than per-interval extrapolation), clean SIGTERM handling for systemd.

### Install on the Pi

```bash
# 1. Get the current repo code onto the Pi (the copy in ~/AIRTUM/pollution_sensors is outdated)
cd ~ && git clone <repo-url> airtum   # or: cd ~/airtum && git pull
cd ~/airtum/payload/sensors

# 2. Dependencies (Bookworm needs the flag; or use a venv)
pip3 install -r requirements.txt --break-system-packages   # now includes bme680 + smbus2

# 3. Quick manual test
python3 sensor_logger.py -v
# Expect within ~10 s: "BME680 found at 0x76" + PM/T/RH/P/gas lines. Ctrl+C to stop.

# 4. Boot-time check (BME680 accepted at 0x76 or 0x77 as of 2026-07-16)
python3 diagnostic.py

# 5. Install the systemd services so everything autostarts on power-up in the field
bash install.sh
systemctl status sensor-logger.service mavlink-bridge.service
```

**Important:** the systemd units expect the repo at `/home/air/airtum`. If you keep it elsewhere, edit `WorkingDirectory`/`ExecStart` in `payload/sensors/systemd/*.service` before `install.sh`. Once the services are installed, stop running the old copy in `~/AIRTUM/pollution_sensors` — two processes must not share the SPS30.

Note: `diagnostic.py` still also expects SCD41 (0x62) and SGP41 (0x59), which aren't wired — it will report FAIL for those and the bridge will forward that to the ground. That's honest, but if you want a clean `PASS` for flights before those sensors arrive, trim `EXPECTED_I2C` in `diagnostic.py` to the sensors actually on board.

---

## Part 3 — Pi → Flight Controller (MAVLink over UART)

### Wiring (3 wires, 3.3 V logic on both sides — no level shifter)

> ⚠️ **Corrected 2026-07-16** against the official ArduPilot AtomRC F405-NAVI page, then updated to the **as-built** wiring: on this board SERIAL2/RX2 sits behind the SBUS inverter (RC-input path — wire nothing there) and USART3 is normally the GPS port. As wired on the aircraft: **Pi → USART1 (T1/R1 pads, SERIAL1)**, **ELRS RX → USART3 (SERIAL3)**, **GPS → UART4 (T4/R4 pads, SERIAL4)**. Known trade-off: USART1 is the only DMA-capable UART and ExpressLRS recommends DMA for its RC+telemetry link — if the Backpack WebUI ever shows drops/buffer overflows, swap the Pi and ELRS connections at the pads AND swap the SERIAL1/SERIAL3 params.

| Raspberry Pi | signal | ATOMRC F405 NAVI |
|---|---|---|
| **Pin 8** (GPIO14, TXD) | Pi transmits → | pad **R1** (USART1 RX) |
| **Pin 10** (GPIO15, RXD) | ← FC transmits | pad **T1** (USART1 TX) |
| Any free GND (pin 34 or 39) | common ground | GND pad next to T1/R1 |

TX crosses to RX. If the bridge later logs nothing coming back, swap the two signal wires — it's the classic mistake and harmless.

Safety rules (a Pi has already been wounded on this project — read these):

- Only ever THREE wires between Pi and FC: TX, RX, GND. **Never** join their 5 V rails; each board keeps its own supply.
- The FC's battery input is 6–30 V. No wire from the FC's power side may ever reach a Pi pin.
- Verify pads with a multimeter before connecting the Pi: FC powered alone, `V⎓ 20` — a genuine UART TX pad idles at ~3.3 V. A pad showing 5 V or battery voltage is the wrong pad. Note: most 5 V pads on this FC are dead on USB power and only live on battery — re-check on battery too.

### Enable the Pi UART

```bash
sudo raspi-config   # Interface Options → Serial Port →
                    #   "login shell over serial?"  → No
                    #   "serial port hardware enabled?" → Yes
sudo reboot
ls -l /dev/serial0  # must exist (on the Pi 5 it points at ttyAMA10 — fine, always use /dev/serial0)
```

### FC parameters

Already in `firmware/ardupilot_params/airtum_lark_v1.param` — load it via Mission Planner → Full Parameter List → Load from file. The relevant lines:

- `SERIAL1_PROTOCOL = 2` (MAVLink2), `SERIAL1_BAUD = 460` (460800 — team decision 2026-07-16; the Pi side defaults to the same rate; SERIAL1 = the T1/R1 pads, as built)
- `LOG_BITMASK` already includes NAMED_VALUE_FLOAT → sensor data also lands in the FC's SD `.bin` log (post-flight fallback)

### Test the bridge

```bash
python3 mavlink_bridge.py -v
# Expect: "AirTUM diag: ..." sent, then 1 Hz NAMED_VALUE_FLOAT sends with no serial errors
```

Then in Mission Planner (FC on USB for this bench test): **Ctrl+F → MAVLink Inspector** or Status tab → you should see `PM2_5`, `TEMP_C`, `RH_PCT`, `PRESSURE`, `GAS_OHM`, `GEIGER_CPM` updating at 1 Hz.

> **If the FC turns out to be fried:** the whole downstream pipeline can still be bench-tested without it — wire the RP1 RX (in MAVLink mode) directly to the Pi's UART (RP1 TX→pin 10, RP1 RX→pin 8, 5 V+GND) and point `mavlink_bridge.py --port /dev/serial0 --baud 460800` at it. RC/servo output obviously won't work; telemetry path will.

---

## Part 4 — FC → RadioMaster over ELRS (MAVLink mode)

One-time setup. This is what your teammate on the ArduPilot laptop is working on — coordinate so it's done once, correctly.

1. **Firmware versions** (ExpressLRS Configurator):
   - Boxer internal TX module: ELRS **4.x** (≥3.5.0 minimum), target *RadioMaster Internal*, regulatory domain **EU-LBT** (Germany — do not flash FCC)
   - TX Backpack: **≥1.5.0** (required for MAVLink-over-WiFi)
   - RP1 V2 Nano RX: same ELRS 4.x, EU-LBT, **same binding phrase**
2. **Wire the RP1 to FC USART3** (as built 2026-07-16): RP1 TX → USART3 RX, RP1 RX → USART3 TX, 5 V, GND. Params already set: `SERIAL3_PROTOCOL=2`, `SERIAL3_BAUD=460`, `RSSI_TYPE=5`, `SR3_*` rates. (DMA caveat: see the warning box in Part 3 — swap with the Pi's USART1 if the link shows drops.)
3. **Bind & switch link mode** (ELRS Lua script on the Boxer):
   - Confirm the **"C"** flag top-right (TX and RX connected)
   - **Power the RX off** (link mode can't change while connected) → main menu → `Link Mode` = **MAVLink**. On ELRS 4.x the RX serial protocol switches to MAVLink automatically when it reconnects
   - TX power **100 mW** (EU legal max), packet rate **F1000** for bench/param work, **333Hz Full** for flying
   - Telemetry ratio locks itself to 1:2 — that's expected, don't fight it
4. **Re-do RC calibration** in Mission Planner afterwards — stick data now arrives via MAVLink (`RC_CHANNELS_OVERRIDE`), and verify arming + failsafe behavior on the bench.

---

## Part 5 — Spawn the UDP port: Backpack WiFi → laptop

This is the part with the trap. Read step 1 twice.

1. On the Boxer: ELRS Lua script → **`Backpack` → `Telemetry` → set to `WiFi`**.
   ⚠️ **Do NOT use `WiFi Connectivity → Enable Backpack WiFi`** — that is *firmware-update* mode, not MAVLink mode. Only the `Backpack → Telemetry → WiFi` path configures MAVLink forwarding and opens the UDP port.
2. The Backpack now either:
   - **AP mode** (default): creates WiFi **`ExpressLRS TX Backpack XXXXXX`**, password **`expresslrs`**, Backpack IP `10.0.0.1`. Join it with the laptop. Range ~5–10 m — keep the laptop near the radio.
   - **Home WiFi (STA) mode** (optional, set once via the Backpack WebUI): Backpack joins a phone hotspot / router, laptop stays on the same network *and keeps internet*. Backpack reachable at `http://elrs_txbp.local`.
3. The Backpack pushes the full MAVLink stream to **UDP port 14550** on the network. Firewall must not block UDP (Windows: allow on first prompt; Linux: `sudo ufw disable` for the field session).
4. **Fan-out** — only one process can bind 14550, and we want Mission Planner *and* our own scripts, so run MAVProxy as the hub on the laptop:

   ```bash
   pip install -r ground_station/requirements.txt        # once
   ./ground_station/start_telemetry.sh                   # Linux/macOS
   ground_station\start_telemetry.bat                    # Windows
   # equivalent to:
   # mavproxy.py --master=udpin:0.0.0.0:14550 --out=udp:127.0.0.1:14551 --out=udp:127.0.0.1:14552
   ```

5. **Mission Planner**: connection dropdown → **UDP** → Connect → port **14551**. HUD comes alive; full parameter download should complete in seconds at F1000.
   (No MAVProxy / quick sanity check only? Connect Mission Planner straight to **14550** — but then nothing else can listen.)
6. **Your data on the laptop**:
   - Mission Planner → **Status → Named Values** (or Ctrl+F → MAVLink Inspector): `PM1_0 … PM10, TEMP_C, RH_PCT, PRESSURE, GAS_OHM, GEIGER_CPM` ticking at 1 Hz, plus GPS/attitude/battery from the FC
   - CSV for the viz pipeline: `python ground_station/live_csv_adapter.py` (listens on 14552, writes `flight_live.csv` in the same schema as post-flight `parse_log.py`)
   - Any custom script: `pymavlink` on `udpin:0.0.0.0:14552`
7. **Link health**: Backpack WebUI (`http://10.0.0.1` → MAVLink tab) shows up/downlink packet counters, drops, and buffer overflows.

---

## Part 6 — Before-flight checklist (every flight day, in order)

Power-on order matters: plane first, then radio, then laptop.

1. ☐ Power the plane. Pi autostarts diagnostic → logger → bridge via systemd (no SSH needed). Give it ~60 s.
2. ☐ Boxer on → Lua script shows **"C"** → `Backpack → Telemetry → WiFi`.
3. ☐ Laptop joins `ExpressLRS TX Backpack XXXXXX` (pw `expresslrs`) or the shared hotspot.
4. ☐ `start_telemetry.sh` running → Mission Planner connected on UDP **14551** → full param download completes.
5. ☐ Messages panel shows **`AirTUM diag: PASS`**. FAIL or nothing → **do not fly**; SSH in / check wiring.
6. ☐ Status → Named Values: PM + `TEMP_C`/`RH_PCT`/`PRESSURE`/`GAS_OHM` + `GEIGER_CPM` all updating at 1 Hz. Sanity-check values: pressure ≈ 950–1030 hPa, temp plausible, PM ≥ 0.
7. ☐ SPS30 warm-up: readings stabilize ~30 s after power-on — don't trust the very first values.
8. ☐ GPS 3D fix, sane HDOP; battery voltage correct in HUD.
9. ☐ RC check: bars in Mission Planner move with the Boxer sticks; control surfaces respond correctly.
10. ☐ Failsafe test: Boxer off → after 5 s FC enters RTL (`FS_LONG_ACTN=1`). Boxer back on → control returns.
11. ☐ Backpack WebUI MAVLink tab: counters increasing, **0 buffer overflows**.
12. ☐ Switch packet rate to **333Hz Full**, confirm TX power 100 mW EU-LBT.
13. ☐ Range check: walk ~50 m, LQ stays healthy.
14. ☐ Arm on the bench once, confirm telemetry keeps flowing while armed.

Post-flight: data exists in three redundant places — laptop `.tlog` + `flight_live.csv`, FC SD `.bin`, and the Pi's own `~/sensor_data/log.csv` (pull with `ground_station/fetch_flight.sh`).

---

## Part 7 — Troubleshooting

| Symptom | Likely cause → fix |
|---|---|
| `i2cdetect` doesn't show 76/77 | VCC/GND wrong, SDA/SCL swapped, or dead board. Try `i2cdetect -y 1` with SPS30 disconnected to isolate |
| BME680 detected but logger says "BME680 not found" | Address mismatch — logger auto-tries 0x76 then 0x77; if it still fails, chip-ID read failed → check for a BMP680/BMP280 clone board |
| Gas resistance reads empty for first minutes | Normal — heater needs to stabilize (`heat_stable`); values appear once stable, and drift downward for the first ~30 min of a cold start |
| SPS30 stopped working after adding BME680 | Loose junction on pins 3/5 — re-crimp; confirm both addresses in `i2cdetect` |
| Bridge: "Could not open /dev/serial0" | Serial console still enabled → raspi-config (Part 3); or user not in `dialout` group |
| Bridge runs, nothing in Mission Planner via USB | TX/RX swapped on UART2, or `SERIAL2_PROTOCOL`≠2, or baud mismatch (both sides 115200) |
| Lua script: no "C" flag | Not bound (binding phrase mismatch) or RX unpowered; re-flash RX with same phrase |
| RC works but no telemetry on handset/GCS | `Link Mode` still `Normal` → set to MAVLink (RX powered **off** while changing) |
| Laptop joins backpack WiFi but UDP silent | Used the wrong WiFi menu (firmware-update mode) → use `Backpack → Telemetry → WiFi`; also check firewall, and that TX↔RX link is up (backpack forwards nothing without a connected RX) |
| Mission Planner "connection refused/timeout" on 14551 | MAVProxy not running (it owns 14550 and feeds 14551) — start it first, or connect directly to 14550 without MAVProxy |
| Param download crawls | Packet rate too low → F1000 on the bench; also confirm `SR3_PARAMS=0` is set (yes, 0 — per ExpressLRS docs) |
| Telemetry stutters in flight | Buffer overflows on Backpack WebUI → reduce `SR3_*` rates or accept 1:2 ratio limits; keep laptop closer to the Boxer in AP mode |

---

## Change Log

- **2026-07-16** — Created. BME680 wiring (shared I2C1 bus, pins 1/14/3/5), updated `sensor_logger.py` (BME680 + robustness — see `payload/sensors/README.md` change log), UDP walkthrough re-verified against expresslrs.org/software/mavlink (v4.0.1 era docs). Corrected the SPS30 SEL-pin note: SEL **grounded** = I²C per Sensirion datasheet; the earlier "leave unconnected" note was wrong.
