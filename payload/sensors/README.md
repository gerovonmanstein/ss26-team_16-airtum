# AirTUM — Pi 5 Sensor Payload Scripts

Goal: everything that runs ON the Raspberry Pi 5 itself to read sensors and self-check at boot, so the plane starts logging the moment it's powered on in the field — no SSH session required.

This is separate from [`payload/scripts/`](../scripts/), which is ground-side post-flight analysis (`.bin` → CSV → heatmap), and from [`payload/firmware/`](../firmware/), which is the old XIAO ESP32-S3 firmware (dead code under the Pi 5 architecture — not yet archived, see `PI5_SENSOR_SETUP_SESSION.md`).

---

Files:
	- `sensor_logger.py` — reads SPS30 (I2C, PM1.0/2.5/4.0/10) and the Geiger counter (GPIO pulse), logs to CSV
	- `diagnostic.py` — boot-time self-check: I2C bus scan for SPS30/SCD41/BME680/SGP41 addresses, Geiger GPIO claimability. Writes a JSON status file, exits non-zero on failure
	- `systemd/sensor-diagnostic.service` — runs `diagnostic.py` once at boot
	- `systemd/sensor-logger.service` — runs `sensor_logger.py` continuously, `After=sensor-diagnostic.service`, auto-restarts on failure
	- `install.sh` — installs Python deps + both systemd units, enables them
	- `requirements.txt` — Pi-side dependencies (includes `lgpio`, required on the Pi 5 — see below)

---

Key Notes:

1. Raspberry Pi 5 GPIO — `lgpio`, not `RPi.GPIO`
	- The Pi 5 uses a new RP1 southbridge chip for GPIO. The classic `RPi.GPIO` library does not support it
	- `gpiozero` (used for the Geiger counter) needs the `lgpio` pin factory instead — already in `requirements.txt`, but flagging because it's an easy thing to hit and get a confusing error from

2. `sensor_logger.py` was not actually in the repo before this pass
	- `PI5_SENSOR_SETUP_SESSION.md` (2026-07-03) described it as delivered, but it was never committed — this folder is the first time it actually exists in the repo. Written to match that session's documented interface (SPS30 driver choice, CSV columns, `-v`/`--geiger-pulse-high` flags), not recovered byte-for-byte

3. `diagnostic.py` is a local check only
	- It confirms sensors respond on the Pi and writes a status file on the Pi itself — it does **not** get that result to the ground station. Getting pre-flight diagnostic status to the ground laptop (and gating flight clearance on it) is tracked as a separate open issue — see repo issues / `PI5_SENSOR_SETUP_SESSION.md`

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
journalctl -u sensor-logger.service -f
```

---

## Change Log

- **2026-07-04** — Created. Adds boot-time autostart (systemd) for sensor logging and a diagnostic self-check, per the open item in `PI5_SENSOR_SETUP_SESSION.md` ("Set up sensor_logger.py as a systemd service for unattended, boot-time start"). Getting diagnostic results to the ground station before flight is intentionally out of scope here — tracked as a separate issue.
