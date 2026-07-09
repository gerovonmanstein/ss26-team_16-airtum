Goal: Connect & control sensors (SPS30, Geiger counter, BME680) and establish telemetry communication between drone and ground

> **⚠️ DECISION UPDATE (2026-07-09):** The open questions in this document are now resolved — see
> **"Decided Architecture (2026-07-09)"** below. Summary: the ELRS 2.4 GHz link does BOTH manual
> RC control and full MAVLink telemetry natively via ExpressLRS **MAVLink mode** (firmware ≥3.5).
> The "MAVLink ↔ CRSF conversion on the companion computer" concept described further down is
> **obsolete** — no conversion code is needed. The SiK radio idea is also dropped. The original
> text is kept below unedited for traceability; where it conflicts with the decided architecture,
> the decided architecture wins. Reasoning in this file's Change Log (bottom).

---

Decided Architecture (2026-07-09):

1. One Shared ELRS 2.4 GHz Link for RC Control AND Telemetry
	- ExpressLRS "MAVLink mode" (TX/RX firmware ≥3.5.0, current 4.0.1) provides RC control uplink and full bidirectional MAVLink telemetry over the single link — officially "a complete replacement for traditional telemetry radios while maintaining RC control functionality" (expresslrs.org/software/mavlink)
	- RC packets keep priority; telemetry rides the return slots at a fixed 1:2 telemetry ratio. Manual takeover latency is unchanged; existing failsafes (FS_SHORT_ACTN=0, FS_LONG_ACTN=1 → RTL) stay valid
	- Verified for our exact hardware: Radiomaster Boxer ELRS (internal ESP module + TX Backpack — both received 2026-07) and Radiomaster RP1 V2 Nano (ESP-based, received 2026-07)

2. No Companion-Side Protocol Conversion
	- The ELRS RX's serial protocol switches to MAVLink; ArduPlane treats it as a normal MAVLink2 serial port (SERIAL3_PROTOCOL=2, SERIAL3_BAUD=460, RSSI_TYPE=5, SR3_* stream rates — see firmware/ardupilot_params/airtum_lark_v1.param)
	- The Raspberry Pi 5 sends plain MAVLink NAMED_VALUE_FLOAT to the FC (UART2); the FC routes it down the ELRS link automatically. The custom "MAVLink → CRSF byte packing" routine planned below is not needed and will not be built

3. SiK Telemetry Radio — Dropped
	- Redundant once the ELRS link carries telemetry (saves ~25–40 €, ~15 g airside, one UART, one antenna)
	- The planned 915 MHz band is a US ISM band and is not license-free in Germany (EU SiK variants are 433/868 MHz) — dropping SiK also removes that compliance problem
	- FC UART4 is now free (SERIAL4_PROTOCOL=-1)

4. Ground Side — Boxer TX Backpack WiFi, No Cables
	- The Boxer's built-in TX Backpack (firmware ≥1.5.0) forwards MAVLink over WiFi as UDP port 14550
	- Laptop joins the `ExpressLRS TX Backpack XXXXXX` AP (password `expresslrs`) or a shared phone hotspot (Backpack "Home WiFi" STA mode)
	- MAVProxy fans the stream out locally: UDP 14551 → Mission Planner, UDP 14552 → custom visualization scripts. Only one process can bind 14550, hence the fan-out
	- Setup, verification checklist, and field guide: [`ground_station/README.md`](../ground_station/README.md)

5. Regulatory (Germany/EU)
	- ELRS firmware regulatory domain: **EU-LBT 2.4 GHz**, TX power ≤ **100 mW EIRP**
	- The "100–250 mW" range suggested below is wrong for Germany — 250 mW is not legal here. 100 mW at 333Hz Full packet rate comfortably covers the ≤1.5 km mission radius

6. Data Available Live on the Ground Laptop
	- Sensor channels (1 Hz): PM1_0, PM2_5, PM4_0, PM10, CO2_PPM, TEMP_C, RH_PCT, PRESSURE, VOC_IDX, NOX_IDX, GEIGER_CPM (NAMED_VALUE_FLOAT)
	- FC state: GPS position/alt, attitude, groundspeed, battery V/A/mAh, flight mode, armed state, EKF status, current waypoint
	- Link health: RSSI/LQ (RSSI_TYPE=5) + packet/drop counters on the Backpack WebUI (http://10.0.0.1)
	- STATUSTEXT messages — including the Pi's boot diagnostic verdict (closes the "pre-flight gate to ground" open issue; see payload/sensors/mavlink_bridge.py)
	- Uplink also works: parameter edits, mission upload, mode changes from Mission Planner

7. Logging — Three Redundant Tiers
	- FC SD card `.bin` (source of truth, incl. NVAL) → existing post-flight pipeline `payload/scripts/parse_log.py` → `heatmap.py`, unchanged
	- Pi 5 local CSV + rotating logs (`payload/sensors/sensor_logger.py`) — survives radio/FC failure; extractable post-landing via `ground_station/fetch_flight.sh`
	- Ground: Mission Planner `.tlog` + `ground_station/live_csv_adapter.py` writing the same CSV schema as `parse_log.py`, so visualizers consume one format live or post-flight

Flight Controller: 
	- ATOMRC F405 NAVI (runs ArduPilot, real-time stabilization, PWM outputs)

On-board Computer Options: 
	- Orange Pi Zero 3
	- Radxa Zero 3W
	- Banana Pi M4 Zero
	- PocketBeagle 2
	- ESP32-S3/C6
	- Odroid N2+

Flight Parameters:
	- Flights up to 3 km diameter, altitude ≤100 m, duration 10–20 min
	- No video streaming, only telemetry & sensor data

Backup Manual Control:
	- Radiomaster Pocket Hall Gimbal Transmitter ELRS Remote Control Portable Lightweight Integrated LED Light Folding Antenna Mode 2 (White)

---

Key Architectural Decisions:

1. Flight Controller & Companion Computer Combo
	- The flight controller is essential for real-time flight stabilisation, motor/servo control, and failsafe
	- The companion computer offloads complex sensor logic and high-level autonomy
	- They work together via MAVLink over UART

2. Companion Computer
	- Currently (04.06.2026) STM32F405 (the microcontroller) on the FC has only 1 MB flash and cannot run Python libraries for the sensors
	- A Linux-based companion computer (e.g., Banana Pi M4 Zero) is required

3. Discussed Question - Can we bypass the FC and directly control everything from the companion computer?
	- No, the companion computer does not have the real-time performance or safety-critical hardware for direct motor control
	- The FC remains the actuator

4. Connection Between Sensors and Companion Computer
	- All candidate Linux boards have GPIO (I2C, SPI, UART)
	- The SPS30, Geiger counter, and BME680 are typically I2C/GPIO
	- Can read them with Python libraries (smbus2, RPi.GPIO, etc.) on the companion computer

5. Companion Computer to Flight Controller Communication
	- Via serial UART using the MAVLink protocol
	- Connect a UART on the companion computer (e.g., /dev/ttyS0) to a free UART on the FC (e.g., TELEM2, SERIAL1)
	- Use pymavlink library (TO BE DISCUSSED)

6. Communication Between Ground (e.g laptop) and Air, Assuming the Decided Flight Parameters Described Above
	- Primary solution: ExpressLRS (ELRS) on 2.4 GHz (TO BE DISCUSSED)
		- Why ELRS: Reliable 3–10 km range, ultra-low latency, simple hardware, independent of cellular networks, legal in Germany (unlicensed ISM band)
			- Bandwidth: ~few KB/s – enough for telemetry & sensor data
			- Encoding: MAVLink over CRSF (the ELRS native protocol). Companion computer converts MAVLink ↔ CRSF
			- Use the same ELRS system for both telemetry and manual control
			- A radiomaster Boxer ELRS (or any ELRS-capable transmitter) can bind to the same air module
			- The companion computer passes through RC channels from ELRS to the FC via MAVLink

Hardware:
	- Air side: 2.4 GHz ELRS receiver (e.g., BetaFPV SuperP, HappyModel EP2) + USB-to-UART adapter → Orange Pi USB (TO BE DISCUSSED)
	- Ground side: 2.4 GHz ELRS transmitter module (e.g., BetaFPV Nano, HappyModel ES24TX Pro) → USB to ground PC
	- Power: Set ELRS to 100–250 mW for 3 km
	- Latency: 3–10 ms (adjustable)

8. Encoding, Emission, and Receiving of Signals (Radio)
	- Encoding: On the companion computer, read sensors, pack data into MAVLink messages. Then convert MAVLink to CRSF (using pymavlink + a small conversion routine)
	- Emission: ELRS receiver module on the drone transmits CRSF frames over 2.4 GHz
	- Reception: Ground ELRS module receives CRSF → USB to ground PC → ground station software (Mission Planner or QGroundControl) decodes MAVLink
	
	- Libraries:
		- pymavlink (Python) for MAVLink handling serial for UART communication
		- No additional encoding libraries – CRSF conversion can be done with simple byte packing (spec available online)

9. Ground Control Software to Use?
	- Mission Planner (Windows) – most feature-rich for ArduPilot
	- QGroundControl (cross-platform) – modern UI, supports UDP telemetry
	- Both can connect to the ELRS ground module's COM port or a UDP bridge

AI Recommended Hardware (Component Recommendation Reason):
	- Companion computer: Banana Pi M4 Zero (or Orange Pi Zero 3) or some other alternative – Linux, GPIO, USB, good community support
	- ELRS air module: BetaFPV SuperP 2.4 GHz – Lightweight, USB-C, easy UART connection
	- ELRS ground module: BetaFPV Nano TX 2.4 GHz – USB plug-and-play to PC
	- RC transmitter (optional backup): Radiomaster Boxer ELRS (or Zorro ELRS) – Native ELRS, binds to same air module
	- Antennas: 2.4 GHz dipole or T-antenna (included with modules) – Sufficient for 3 km

---

System Architecture & Communication Stack

Flight Controller + Companion Computer Rationale
	- Flight Controller: Real-time actuator control (motors, servos); STM32F405 has only ~1 MB Flash and limited RAM (~64-96 KB). Cannot execute Python or complex sensor drivers. Requires deterministic timing for flight stabilization loops
	- Companion Computer: Sensor processing, telemetry encoding, MAVLink-to-CRSF conversion; Linux-based board with GPIO access (I2C/SPI/UART), sufficient memory for Python libraries (smbus2, RPi.GPIO), and USB connectivity to ground station

---

Protocol Implementation Details

MAVLink Between FC and CC
	- Connection: Serial UART via jumper wires (TX → RX, RX → TX, GND → GND) using USB-to-TTL adapter or direct GPIO pins; FC has dedicated UART headers: TELEM1/2, SERIAL1
	- Baud Rate: Typically 57600 or 921600 bps (configurable in ArduPilot SERIAL1/TELEM2 settings)
	- Message Types:
		- SystemStatus, VehicleControlTarget, Telemetry for flight data
		- Custom messages via MAVLink extension if sensor-specific telemetry required

ELRS CRSF Protocol (Air-to-Ground)
	- Frequency Band: 2.4 GHz ISM band (unlicensed, legal in Germany/EU)
	- Bandwidth: ~10–50 KB/s sufficient for text-based telemetry (no video)
	- Latency: 3–10 ms adjustable (configurable on ELRS modules)
	- Encoding Scheme:
		- MAVLink packets converted to CRSF frames via byte-level packing
		- Requires pymavlink + custom conversion routine (CRSF spec available at https://github.com/ELRS-Beta/CRSF-specification)

Signal Encoding & Transmission Process
	- 1. Data Collection (CC): Python reads sensors via GPIO/I2C using smbus2 or RPi.GPIO libraries
	- 2. Packet Construction: Data packed into MAVLink message (telemetry package)
	- 3. Protocol Conversion:
		- Use pymavlink to serialize MAVLink messages
		- Custom byte packing converts MAVLink struct → CRSF frame format
	- 4. Transmission: ELRS air module transmits over 2.4 GHz with configurable power/antenna gain
	- 5. Reception (Ground):
		- Nano TX receives CRSF frames via USB
		- pymavlink library on ground PC decodes MAVLink messages

---

Radio Link Implementation

Hardware Configuration

Air Module (Drone Side)
	- Recommended: BetaFPV SuperP or HappyModel EP2
	- Power Level: Set to 100–250 mW for 3 km range in open environment
	- Antenna: Dipole or T-antenna included; orientation critical for line-of-sight (LoS)
	- Connection: USB-C to Banana Pi M4 Zero / Orange Pi Zero 3

Ground Module (Station Side)
	- Recommended: BetaFPV Nano TX or HappyModel ES24TX Pro
	- Power Source: USB power from ground laptop
	- Software Interface: COM port accessible via serial cable/USB-to-UART bridge

Binding & Configuration Procedure
	- Bind Radiomaster Boxer transmitter to ELRS air module using transmitter's "bind" button
	- Configure power level: Menu → Power → Set to ~150 mW (balance between range and interference)
	- Verify link via Mission Planner/QGroundControl telemetry panel showing sensor data

---

Manual Control & Backup Systems

Why Dedicated Radio is Required
	- Real-time constraints: Flight controllers require <20 ms response time for motor control; Internet/P2P protocols lack the latency guarantees and reliability of dedicated RF links
	- Fail-safe requirements: Cellular networks (4G/5G) or Wi-Fi are not guaranteed during flight; radio link provides independent communication channel

Radiomaster Pocket Hall Gimbal Transmitter Integration
	- Protocol Support: Native ELRS support allows direct binding to air module
	- Channel Mapping:
		- Channel 1 → Throttle (motor control)
		- Channel 2 → Aileron/Directional
		- Channel 3 → Elevator/Pitch
		- Channel 4 → Rudder/Yaw
	- Hand-off Mechanism: If autonomous system fails, manual pilot can take over via ELRS transmitter bound to same air module

Safety Considerations
	- Diversity Reception: Air module and ground module should be physically separated (>20 m) if possible
	- Frequency Planning: Ensure no co-channel interference with other ELRS users in vicinity (check local frequency bands)
	- Power Management: Maintain sufficient battery margin on drone for radio transmission during emergencies

---

Ground Control Software

Mission Planner (Windows Recommended)
	- Connect to FC via USB/Serial → Configure COM port settings
	- Add ELRS Radio link:
		- Frequency: 2400 MHz
		- Power: Auto or manual (150 mW recommended)
		- Receive Mode: UART to Ground Station
	- Sensor Configuration:
		- Disable video streaming ("no video required")
		- Enable telemetry packages for sensors

QGroundControl (Cross-platform)
	- Flight Mode → Configure Radio Links → Add ELRS connection
	- Telemetry Display:
		- Show sensor data streams in real-time panel
		- Set update rate to ~1–10 Hz (sufficient for environmental monitoring)

MAVLink Bridge Alternative
	- If Mission Planner/QGC don't support direct ELRS, use UDP bridge software on ground PC
	- Ground station → UDP socket → pymavlink decoder → Display console output

---

Hardware Procurement Specifications

Companion Computer
	- Recommended Model: Banana Pi M4 Zero
	- Part Number/Notes: BM4Z-2018
	- Quantity: 1x
	- Rationale: ARM Cortex-A72, 1 GB RAM sufficient for sensors + OS

Flight Controller
	- Recommended Model: ATOMRC F405 NAVI
	- Part Number/Notes: ATOMRC-F405-Navi
	- Quantity: 1x
	- Rationale: ArduPilot optimized, proven stability

ELRS Air Module
	- Recommended Model: BetaFPV SuperP
	- Part Number/Notes: BETA-SuperP
	- Quantity: 1x
	- Rationale: USB-C power, built-in antenna, 2.4 GHz

ELRS Ground Module
	- Recommended Model: BetaFPV Nano TX
	- Part Number/Notes: BETA-NanoTX
	- Quantity: 1x
	- Rationale: Plug-and-play USB connection to PC

RC Transmitter
	- Recommended Model: Radiomaster Pocket Hall Gimbal ELRS
	- Part Number/Notes: RMT-Pocket-Hall-ELRS
	- Quantity: 1x
	- Rationale: Manual backup control, lightweight

Antennas
	- Recommended Model: Dipole/T-Antenna (included)
	- Part Number/Notes: Standard
	- Quantity: Included
	- Rationale: Line-of-sight for 3 km range

_(ALL RECOMMENDED HARDWARE SHOULD BE DOUBLE CHECKED!)_

---

Flight Requirements

Operational Envelope
	- Flight radius: ≤3 km diameter (~1.5 km from launch point)
	- Maximum altitude: ≤100 m Above ground
	- Mission duration: 10–20 minutes per flight
	- Payload capacity: Sensor's data & remote controller commands

Primary Objectives
	- Real-time environmental monitoring via sensor suite
	- Automated telemetry transmission to ground station
	- Manual backup control capability for autonomous recovery

---

Companion Computer Options Comparison (superseded — Raspberry Pi 5 confirmed 2026-07-03, see `PI5_SENSOR_SETUP_SESSION.md`)

Banana Pi M4 Zero
	- Advantages: ARM Cortex-A72, sufficient RAM for sensor libraries, GPIO headers
	- Constraints: Limited USB ports
	- Recommended Use Case: Primary telemetry computer

Orange Pi Zero 3
	- Advantages: Dual-core Cortex-A53, cost-effective
	- Constraints: USB-C power requirements only
	- Recommended Use Case: Budget option

ESP32-S3/C6
	- Advantages: Ultra-low power, built-in WiFi/BT (if cellular backup needed)
	- Constraints: Limited GPIO pins for sensors
	- Recommended Use Case: Backup or lightweight option

Odroid N2+
	- Advantages: High-performance ARM Cortex-A57/A53
	- Constraints: Higher power consumption, bulkier
	- Recommended Use Case: Mission-critical applications

---

Reference links (Decided Architecture)
	- ExpressLRS MAVLink mode (https://www.expresslrs.org/software/mavlink/) — requirements, FC params, packet rates, Backpack WiFi/UDP, standalone telemetry-radio mode
	- ArduPilot: Crossfire and ELRS RC systems (https://ardupilot.org/plane/docs/common-tbs-rc.html) — "MAVLink protocol for telemetry and embedded RC control"
	- ExpressLRS TX Backpack setup (https://www.expresslrs.org/hardware/backpack/backpack-tx-setup/)
	- [`ground_station/README.md`](../ground_station/README.md) — ground-side setup, fan-out, verification checklist
	- [`payload/sensors/README.md`](../payload/sensors/README.md) — Pi-side MAVLink bridge

---

## Change Log

- **2026-07-09** — Added the "Decided Architecture" section resolving this document's open questions (all previously marked TO BE DISCUSSED): the shared ELRS 2.4 GHz link carries both RC control and MAVLink telemetry via ExpressLRS MAVLink mode — verified against the official ExpressLRS documentation and ArduPilot wiki, and possible with the exact hardware already purchased (Boxer + RP1 V2 Nano, both received). Consequences: the "MAVLink ↔ CRSF conversion on the companion computer" plan (sections 6/8 below) is obsolete and will not be built — ELRS speaks MAVLink natively since 3.5.0 (the original plan predates awareness of this feature); the SiK radio is dropped (redundant + the planned 915 MHz band is not license-free in Germany); the hardware recommendations for BetaFPV air/ground modules are superseded by the already-purchased Radiomaster equivalents. Original text intentionally left unedited below the marker for traceability. Implementation: `firmware/ardupilot_params/airtum_lark_v1.param`, `payload/sensors/mavlink_bridge.py`, `ground_station/`.
