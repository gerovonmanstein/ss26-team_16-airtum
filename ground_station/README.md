# AirTUM — Ground Station (ELRS MAVLink Mode)

Goal: Get every byte of telemetry — flight state AND the Pi 5's air-quality sensor data — from the plane onto the ground laptop live, over the same ELRS 2.4 GHz link that carries manual RC control, and feed it simultaneously to Mission Planner and to the team's custom visualization scripts.

Hardware (all received, nothing to buy):
	- Ground: Radiomaster Boxer ELRS — internal ESP ELRS module + built-in TX Backpack (WiFi)
	- Air: Radiomaster RP1 V2 Nano ELRS RX on FC USART3 (SERIAL3, as wired 2026-07-16; the Pi companion took USART1/T1-R1, GPS moves to UART4 — see param file Change Log entries 2 & 3 for the full mapping story and the DMA caveat)
	- Laptop: any machine with WiFi — no cables, no USB radio, no external antenna

---

Key Architectural Decisions:

1. One Link for RC Control and Telemetry (ExpressLRS MAVLink Mode)
	- ELRS ≥3.5.0 carries RC uplink and full bidirectional MAVLink telemetry over the single 2.4 GHz link — a complete replacement for a separate telemetry radio (SiK dropped 2026-07-09, see `docs/drone-telemetry-&-drone-to-ground-comms.md`)
	- RC keeps priority; telemetry ratio is locked at 1:2 in MAVLink mode. Manual takeover is unaffected
	- Because the Boxer's ELRS is an internal module, the GCS connection MUST go through the TX Backpack's WiFi (USB-to-radio is not available for internal modules) — which is exactly what removes all ground wiring

2. UDP Fan-Out on the Laptop (MAVProxy)
	- The Backpack pushes MAVLink as UDP to port 14550, but only ONE process can bind that port
	- `start_telemetry.sh` / `.bat` runs MAVProxy as a hub: binds 14550, mirrors everything to 14551 (Mission Planner) and 14552 (custom visualizers / `live_csv_adapter.py`)
	- Every consumer sees the identical stream; adding another visualizer = adding another `--out` line

3. One CSV Schema for Live and Post-Flight Data
	- `live_csv_adapter.py` writes rows in exactly the schema `payload/scripts/parse_log.py` produces from the .bin log (`timestamp_s, lat, lon, alt_m, PM1_0 … NOX_IDX` + `GEIGER_CPM`)
	- Consequence: visualization modules (coordinating with Iman, @zkcimn) are written ONCE against one input format and work unchanged in the field (live) and after landing (log replay)

4. Regulatory (Germany)
	- ELRS firmware: EU-LBT regulatory domain, TX power ≤ 100 mW EIRP — do not exceed, do not flash FCC builds
	- 100 mW at 333Hz Full covers the ≤1.5 km mission radius with margin

---

One-Time Setup (bench):

1. Firmware (ExpressLRS Configurator on the laptop)
	- Boxer internal TX → ELRS 4.x, target "RadioMaster Internal", domain EU-LBT, via WiFi update mode
	- TX Backpack → ≥1.5.0 (required for MAVLink-over-WiFi forwarding)
	- RP1 V2 Nano → same ELRS 4.x EU-LBT, same binding phrase
	- Bind, then confirm the "C" (connected) flag in the ELRS Lua script

2. Link mode (ELRS Lua script on the Boxer)
	- `Link Mode = MAVLink` (RX must be powered off while changing; ELRS 4.x switches the RX serial protocol automatically)
	- TX power 100 mW; packet rate F1000 for bench/param work, 333Hz Full for flying

3. Flight controller (already in `firmware/ardupilot_params/airtum_lark_v1.param`)
	- `SERIAL3_PROTOCOL=2`, `SERIAL3_BAUD=460`, `RSSI_TYPE=5`, `SR3_*` stream rates (matches the as-built wiring — see param file Change Log)
	- RC calibration in Mission Planner after switching (sticks now arrive via MAVLink)

4. Laptop Python environment
	- `pip install -r ground_station/requirements.txt` (pymavlink + MAVProxy)

---

Field Procedure (every flight day):

1. Power the plane (Pi 5 autostarts its logger + MAVLink bridge via systemd — no SSH needed)
2. Boxer on → ELRS Lua script → `Backpack` → `Telemetry` → `WiFi`
	- ⚠️ Do NOT use `WiFi Connectivity → Enable Backpack WiFi` — that is firmware-update mode, not MAVLink mode
3. Laptop joins WiFi `ExpressLRS TX Backpack XXXXXX`, password `expresslrs` (Backpack IP: 10.0.0.1). Alternative: Backpack "Home WiFi" STA mode on a phone hotspot, so the laptop keeps internet
4. Run `./start_telemetry.sh` (Linux/macOS) or `start_telemetry.bat` (Windows)
5. Mission Planner → connection dropdown → UDP → port **14551** → Connect
6. Custom visualizers / CSV: `python live_csv_adapter.py` (listens on 14552, writes `flight_live.csv`); any other script connects to `udpin:0.0.0.0:14552` with pymavlink

Pre-flight verification checklist:
	- ☐ Lua shows "C"; Backpack WebUI (http://10.0.0.1 → MAVLink tab) shows up/downlink counters increasing, 0 buffer overflows
	- ☐ Mission Planner: full parameter download completes (seconds at F1000)
	- ☐ Messages panel shows `AirTUM diag: PASS` (sent by the Pi's mavlink_bridge.py — if it shows FAIL or nothing, do not fly)
	- ☐ Status → Named Values: PM/CO₂/…/GEIGER_CPM updating at 1 Hz
	- ☐ RC bars move with the Boxer sticks; failsafe test: Boxer off → RTL after 5 s (`FS_LONG_ACTN=1`)
	- ☐ Switch packet rate to 333Hz Full before takeoff

---

Files:
	- `start_telemetry.sh` / `start_telemetry.bat` — MAVProxy fan-out launcher (14550 → 14551 + 14552)
	- `live_csv_adapter.py` — MAVLink → live CSV in the `parse_log.py` schema, for the visualization modules
	- `fetch_flight.sh` — post-landing fallback: rsync the Pi's CSVs to the laptop over SSH (hotspot or USB-C gadget), then optionally run the CSV→heatmap step
	- `requirements.txt` — laptop-side dependencies

Fallbacks if the radio link is unavailable:
	- FC SD card `.bin` → `payload/scripts/parse_log.py` → `heatmap.py` (works with zero radio hardware)
	- `./fetch_flight.sh` — pulls the Pi's own CSV log over SSH after landing (`airtum-pi.local`, see `docs/raspberry_pi_5.md` for network access)
	- FC-less bench testing: the RP1 RX in MAVLink mode can be wired directly to a Pi UART and driven with pymavlink — the whole ground pipeline works without a flight controller (no RC/servo output; bench only)

---

Flagged, Not Yet Actioned:

	- Arming interlock on the diagnostic verdict: the PASS/FAIL is now *visible* on the ground (STATUSTEXT), but nothing *prevents* arming on FAIL — needs a decision (GCS-side check script vs. ArduPilot arming-check hook)
	- `SERIAL2_BAUD` 115200 → 921600 (ArduPilot Pi-companion recommendation) — one-line change in the .param + `--baud` in `mavlink-bridge.service`, held for team sign-off
	- Visualization modules themselves — coordinating with Iman (@zkcimn); `live_csv_adapter.py` defines the interface they consume

---

Reference links
	- ExpressLRS MAVLink mode (https://www.expresslrs.org/software/mavlink/)
	- ExpressLRS TX Backpack setup (https://www.expresslrs.org/hardware/backpack/backpack-tx-setup/)
	- ArduPilot: Crossfire and ELRS RC systems (https://ardupilot.org/plane/docs/common-tbs-rc.html)
	- MAVProxy documentation (https://ardupilot.org/mavproxy/)
	- [`docs/drone-telemetry-&-drone-to-ground-comms.md`](../docs/drone-telemetry-&-drone-to-ground-comms.md) — decided architecture + rationale
	- [`payload/sensors/README.md`](../payload/sensors/README.md) — the plane-side half of this pipeline

---

## Change Log

- **2026-07-09** — Created, together with the ELRS-MAVLink-mode decision (see `docs/drone-telemetry-&-drone-to-ground-comms.md` Change Log). Written in the style of that document: numbered architectural decisions, flagged/not-yet-actioned items, reference links.
