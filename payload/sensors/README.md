# AirTUM — Pi 5 Sensor Payload Scripts

Goal: everything that runs ON the Raspberry Pi 5 itself to read sensors and self-check at boot, so the plane starts logging the moment it's powered on in the field — no SSH session required.

This is separate from [`payload/scripts/`](../scripts/), which is ground-side post-flight analysis (`.bin` → CSV → heatmap), and from [`payload/firmware/`](../firmware/), which is the old XIAO ESP32-S3 firmware (dead code under the Pi 5 architecture — not yet archived, see `PI5_SENSOR_SETUP_SESSION.md`).

---

Files:
	- `sensor_logger.py` — reads SPS30 (I2C, PM1.0/2.5/4.0/10) and the Geiger counter (GPIO pulse), logs to CSV
	- `diagnostic.py` — boot-time self-check: I2C bus scan for SPS30/SCD41/BME680/SGP41 addresses, Geiger GPIO claimability. Writes a JSON status file, exits non-zero on failure
	- `mavlink_bridge.py` — (new 2026-07-09) tails the logger's CSV and injects the values into the FC as MAVLink `NAMED_VALUE_FLOAT` at 1 Hz over UART (GPIO14/15 → FC UART2), plus a heartbeat and the diagnostic verdict as `STATUSTEXT`. This is the Pi-side replacement for the retired ESP32-S3 firmware's MAVLink job, and — via ELRS MAVLink mode — what puts live sensor data on the ground laptop (see `ground_station/README.md`)
	- `systemd/sensor-diagnostic.service` — runs `diagnostic.py` once at boot
	- `systemd/sensor-logger.service` — runs `sensor_logger.py` continuously, `After=sensor-diagnostic.service`, auto-restarts on failure
	- `systemd/mavlink-bridge.service` — runs `mavlink_bridge.py` continuously, `After=sensor-logger.service`, auto-restarts on failure
	- `install.sh` — installs Python deps + all three systemd units, enables them
	- `requirements.txt` — Pi-side dependencies (includes `lgpio`, required on the Pi 5 — see below; `pymavlink` for the bridge)

---

Key Notes:

1. Raspberry Pi 5 GPIO — `lgpio`, not `RPi.GPIO`
	- The Pi 5 uses a new RP1 southbridge chip for GPIO. The classic `RPi.GPIO` library does not support it
	- `gpiozero` (used for the Geiger counter) needs the `lgpio` pin factory instead — already in `requirements.txt`, but flagging because it's an easy thing to hit and get a confusing error from

2. `sensor_logger.py` was not actually in the repo before this pass
	- `PI5_SENSOR_SETUP_SESSION.md` (2026-07-03) described it as delivered, but it was never committed — this folder is the first time it actually exists in the repo. Written to match that session's documented interface (SPS30 driver choice, CSV columns, `-v`/`--geiger-pulse-high` flags), not recovered byte-for-byte

3. ~~`diagnostic.py` is a local check only~~ — resolved 2026-07-09
	- `mavlink_bridge.py` now forwards the diagnostic verdict (PASS / FAIL per sensor) to the ground station as `STATUSTEXT` messages on startup — visible in Mission Planner's message panel before arming, no SSH session needed. Gating arming on it (an actual interlock, not just a visible message) remains open — a message the crew can ignore is not a gate

4. `mavlink_bridge.py` reads the CSV, not the sensors
	- Two processes must not share the SPS30 on the I2C bus, so `sensor_logger.py` stays the single hardware owner and the bridge tails its CSV (last row, O(1) read). Consequence: bridge data is at most one second stale — irrelevant at a 1 Hz rate
	- Channels for sensors not yet wired (SCD41, BME680, SGP41 — still to order) are skipped automatically until their columns appear in the CSV — no code change needed when they arrive
	- Baud: 115200, matching `SERIAL2_BAUD,115`. The pending 921600 change (ArduPilot Pi-companion recommendation, needs team sign-off) requires updating the `.param`, this service file's `--baud` flag, and nothing else

---

Install (run on the Pi):

```bash
cd payload/sensors
bash install.sh
```

Adjust `WorkingDirectory`/`ExecStart` in both `.service` files first if the repo isn't checked out at `/home/air/airtum`.

Check it's running:

```bash
systemctl status sensor-diagnostic.service
systemctl status sensor-logger.service
systemctl status mavlink-bridge.service
journalctl -u mavlink-bridge.service -f
```

For the MAVLink bridge, the Pi's UART must be enabled first: `enable_uart=1` in `/boot/firmware/config.txt` and the serial login console disabled (`raspi-config` → Interface Options → Serial Port → login shell **No**, serial hardware **Yes**).

---

## Change Log

- **2026-07-16** — BME680 wired in (shared I2C1 bus: VCC→pin 1 3.3 V, GND→pin 14, SDA→pin 3, SCL→pin 5; address 0x76/0x77 auto-detected). `sensor_logger.py` rewritten: adds `temp_c`/`rh_pct`/`pressure_hpa`/`gas_res_ohm` columns (bridge names — picked up automatically), persistent SPS30 connection with `start_measurement` + auto-reconnect (the previous per-read reopen never started measurement), graceful degradation when a sensor is absent, CSV append on restart. `mavlink_bridge.py`: `gas_res_ohm → GAS_OHM` mapping added. `diagnostic.py`: BME680 accepted at 0x76 or 0x77. Corrected the SPS30 SEL note: SEL **grounded** = I²C per the Sensirion datasheet (flying wiring is correct; the earlier "leave unconnected" note was wrong). Full walkthrough incl. ground link: `docs/bme680_and_telemetry_walkthrough.md`.
- **2026-07-09** — Added `mavlink_bridge.py` + `systemd/mavlink-bridge.service`: Pi-side MAVLink injection into the FC (NAMED_VALUE_FLOAT ×11 incl. the new `GEIGER_CPM`, heartbeat, diagnostic verdict as STATUSTEXT). Replaces the MAVLink role of the retired ESP32-S3 firmware and closes the "get diagnostic status to the ground station" open item (visibility only — arming interlock still open). Reads the logger's CSV instead of the sensors directly so the I2C bus keeps a single owner. `install.sh` and `requirements.txt` (pymavlink) updated. Ground-side counterpart: `ground_station/`.
- **2026-07-04** — Created. Adds boot-time autostart (systemd) for sensor logging and a diagnostic self-check, per the open item in `PI5_SENSOR_SETUP_SESSION.md` ("Set up sensor_logger.py as a systemd service for unattended, boot-time start"). Getting diagnostic results to the ground station before flight is intentionally out of scope here — tracked as a separate issue.
