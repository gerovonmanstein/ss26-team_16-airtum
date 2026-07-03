# AirTUM — Raspberry Pi 5 Companion Computer: Setup & Architecture Decision

Goal: Get the team's Raspberry Pi 5 running headless, confirm its role in the sensor payload, and validate first sensor readout (SPS30 PM sensor, Geiger radiation sensor).

Companion Computer:
	- Raspberry Pi 5 (gifted by the university), OS: Raspberry Pi OS Lite (64-bit)

---

Key Architectural Decisions:

1. Raspberry Pi 5 Replaces the XIAO ESP32-S3
	- The currently committed design (`README.md`, `docs/architecture.md`, `docs/hardware_list.md`, `payload/firmware/src/main.cpp`, all from early May) has no companion computer at all — a Seeed XIAO ESP32-S3 reads all four air-quality sensors and talks MAVLink directly to the AtomRC F405-NAVI flight controller
	- A later, still-in-discussion doc (`docs/drone-telemetry-&-drone-to-ground-comms.md`, June 5) recommends a Banana Pi M4 Zero instead, likely for weight reasons (900 g MTOW cap for EU Open Category A1/A3)
	- Decision (confirmed): the Raspberry Pi 5 replaces the XIAO ESP32-S3 entirely. The Pi 5 was gifted by the university — zero additional hardware cost outweighs the weight/power tradeoff discussed in the June 5 doc
	- The Pi reads all sensors directly (I2C/UART) and talks MAVLink to the FC itself

2. GPS Stays on the Flight Controller
	- GPS (Matek M10Q-5883) stays wired directly to the FC (UART1), per standard ArduPilot architecture — the flight controller's EKF needs the raw GPS feed for navigation/failsafes
	- The companion computer does not need its own GPS; if needed, it can read `GLOBAL_POSITION_INT` from the FC over MAVLink
	- Confirmed against ArduPilot's own documentation

3. Network Access for Headless Setup — Personal Hotspot, Not Eduroam
	- eduroam is WPA2-Enterprise, which Raspberry Pi Imager's headless wifi field does not support directly
	- Many eduroam deployments enable client isolation, which blocks the laptop and Pi from reaching each other over SSH even if the Pi could join
	- A personal mobile hotspot avoids both problems and is what Imager's headless config is built for
	- Full connection details (SSH access, hotspot requirement, future multi-hotspot plan) → [`docs/raspberry_pi_5.md`](docs/raspberry_pi_5.md)

---

Flagged, Not Yet Actioned (needs team consult, per repo ground rules):
	- `payload/firmware/` (the ESP32-S3 PlatformIO project) is now dead code under this plan — team should decide archive vs. remove
	- `docs/architecture.md`'s SPS30 SEL-pin wiring note has been corrected (was backwards relative to the Sensirion datasheet) — see `docs/architecture.md` Change Log
	- `firmware/ardupilot_params/airtum_lark_v1.param` has `SERIAL2` set to 115200 baud (matched to the old ESP32 link); ArduPilot's own Pi companion-computer docs recommend 921600 baud instead — one-line change, held for team sign-off
	- Weight/power budget: a Pi 5 + dedicated 5V/5A UBEC needs to be weighed against the 900 g MTOW target once physically assembled — see `docs/architecture.md` Weight Budget flag

---

Physical Wiring — Confirmed and Validated

The hardware team pre-wired 8 GPIO pins on the Pi before handoff. Cross-checked against photos and an annotated pinout diagram, then validated against the official SPS30 datasheet before connecting anything live.

| Sensor | Pi pin | Function |
|---|---|---|
| SPS30 | 3 | GPIO2 / I2C1 SDA |
| SPS30 | 4 | 5V (VDD) |
| SPS30 | 5 | GPIO3 / I2C1 SCL |
| SPS30 | 6 | GND |
| SPS30 | 9 | GND, tied to SEL pin → selects I2C mode |
| Geiger counter | 17 | 3.3V |
| Geiger counter | 18 | GPIO24 (digital pulse output) |
| Geiger counter | 20 | GND |

Note: the SPS30 datasheet requires SEL to be grounded before or at the same moment the sensor powers up, or it latches into UART mode until fully power-cycled. Initial bring-up hit an `I2C transceive failed: [Errno 121] Remote I/O error` / empty `i2cdetect` scan even with otherwise-correct wiring — resolved by disconnecting VDD, confirming SEL was already grounded, then reconnecting VDD. Sensor showed up at I2C address `0x69` immediately after.

Open item: exact Geiger counter model/tube is still unconfirmed, needed to convert counts-per-minute into an actual dose rate (µSv/h). The logger currently records raw CPM, valid on its own but not yet dose-calibrated.

---

Software Delivered

`sensor_logger.py` — reads both sensors and logs to CSV, with `logging`-module output (console + rotating log file).
	- SPS30 read via Sensirion's official `sensirion-i2c-sps30` driver over `/dev/i2c-1`
	- Geiger pulses counted via `gpiozero.Button` on GPIO24 (configurable pulse polarity via `--geiger-pulse-high`)
	- CSV columns: `timestamp_utc`, `pm1_0_ugm3`, `pm2_5_ugm3`, `pm4_0_ugm3`, `pm10_ugm3`, `nc0_5`/`nc1_0`/`nc2_5`/`nc4_0`/`nc10_0` (particle number counts, #/cm³), `typical_particle_size_nm`, `geiger_counts`, `geiger_cpm`
	- `-v/--verbose` flag for DEBUG-level output (logs every individual Geiger pulse)

First live test: breathing directly on the SPS30 produced a clear, repeatable spike (PM1.0 baseline ~1 µg/m³ → peak 4 µg/m³, particle counts ~5 → ~29/cm³, decaying back over ~30 s) — confirms sensor and wiring are working. Note: most likely breath moisture/aerosol scattering the laser, not a real pollution event — the SPS30 has no gas-sensing capability and cannot detect CO₂ (that's the SCD41's job, not yet wired in).

---

Open Items / Next Steps
	- Confirm Geiger counter model for CPM → µSv/h calibration
	- Check whether the SCD41/BME680/SGP41 breakouts have onboard I2C pull-ups before adding them to the same bus as the SPS30
	- Wire and test MAVLink link from Pi (GPIO14/15) to FC UART2 (not done yet — separate from this session's wiring)
	- ~~Set up `sensor_logger.py` as a `systemd` service for unattended, boot-time start~~ — done, see [`payload/sensors/`](payload/sensors/) (2026-07-04): boot-time diagnostic + auto-starting logger via systemd. Diagnostic result stays local to the Pi for now — getting it to the ground station and gating flight clearance on it is tracked as a separate issue, not yet built
	- Team decisions pending: fate of the old ESP32-S3 firmware, `SERIAL2_BAUD` change, physical weight check of the Pi 5 + UBEC assembly against the 900 g MTOW target
	- New, tracked as future issues (not yet scoped): (1) ground-side pre-flight verification gate using the diagnostic status, (2) radio-link research for getting Pi data to ground given ELRS is already reserved for manual control, (3) live/general data visualization, coordinating with Iman (@zkcimn)

---

Reference links
	- Raspberry Pi 5 product page (https://www.raspberrypi.com/products/raspberry-pi-5/)
	- Sensirion SPS30 product page (https://sensirion.com/products/catalog/SPS30) · datasheet (https://sensirion.com/media/documents/8600FF88/64A3B8D6/Sensirion_PM_Sensors_Datasheet_SPS30.pdf)
	- Sensirion python-i2c-sps30 driver (https://github.com/Sensirion/python-i2c-sps30)
	- ArduPilot: Communicating with Raspberry Pi via MAVLink (https://ardupilot.org/dev/docs/raspberry-pi-via-mavlink.html)
	- Matek M10Q-5883 GPS/compass (https://www.mateksys.com/?portfolio=m10q-5883)
	- AtomRC F405-NAVI flight controller (https://atomrc.com/products/atomrc-fixed-wing-flight-controller-f405-navi)
	- [`docs/raspberry_pi_5.md`](docs/raspberry_pi_5.md) — SSH access, hotspot requirement, future multi-hotspot access plan
	- [`payload/sensors/`](payload/sensors/) — sensor logger, boot-time diagnostic, systemd autostart

---

## Change Log

- **2026-07-04** — Rewritten to match the tone/structure of `docs/drone-telemetry-&-drone-to-ground-comms.md` (numbered architectural decisions, flagged/"needs team consult" items, no first-person narrative). No technical content removed — the Wi-Fi troubleshooting narrative was condensed into decision #3 and moved into the new `docs/raspberry_pi_5.md`, which also drops the literal hotspot SSID that was previously quoted here (avoid publishing real network names in a public repo). Sensor rename BME688 → BME680 applied (see `docs/architecture.md` Change Log for why).
