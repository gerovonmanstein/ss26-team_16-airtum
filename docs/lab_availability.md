# AirTUM — CPS Lab Asset Analysis

Cross-reference of the **CPS Laboratory Assets v2 (April 2026)** against our project needs.

Each item is ranked on three attributes:
- **Relevance** — 🔴 Essential / 🟡 Useful / 🟢 Nice-to-have / ⚫ Not needed
- **Availability** — ✅ Available · ⚠️ Limited · ❌ Unavailable
- **Cost saved** — estimated € we avoid spending if we use the lab item

---

## Ranked Lab Assets — AirTUM Relevance

| Rank | Lab Item (CSV Name) | Qty Available | Relevance | Availability | Cost Saved | Use in AirTUM |
|:--|:--|:--|:--|:--|:--|:--|
| 1 | **3D Printer — Anycubic Kobra Neo** | 1 | 🔴 Essential | ✅ Available | ~0 € (no rental fee) | Print all airframe + nose bay parts (~20–30 h) |
| 2 | **Soldering Iron** (×2) + **Stand** + **Solder Wire** + **Desoldering Pump** + **Wick** | — | 🔴 Essential | ✅ Available | ~30–50 € | All wiring, connectors, SMD work |
| 3 | **Dupont Connector Kit + Crimp Tool** (1550 pcs) | 1 | 🔴 Essential | ✅ Available | ~10–15 € | Servo extension crimping, FC wiring harness |
| 4 | **Resistor Kit — BOJACK** (25 values, 1000 pcs, 4.7 kΩ confirmed) | 1 | 🔴 Essential | ✅ Available | ~2–3 € | I²C pull-up resistors (4× 4.7 kΩ) |
| 5 | **Electrolytic Capacitor** (100 µF, ×10) | 10 | 🔴 Essential | ✅ Available | ~2–3 € | Bulk caps on 5 V rail (SPS30 fan spike suppression) |
| 6 | **Ceramic Capacitor** (100 nF, >15 pcs) | >15 | 🔴 Essential | ✅ Available | ~2–3 € | Decoupling caps for sensor 3.3 V rail |
| 7 | **Super Glue — TEDi** (×2) | 2 | 🔴 Essential | ✅ Available | ~4–7 € | Bonding fuselage segments and wing parts |
| 8 | **Hook and Loop Tape — Blooven** (12 pcs, 10×3 cm) | 12 | 🔴 Essential | ✅ Available | ~4–6 € | Battery retention strap inside fuselage |
| 9 | **Steel Wire** | 1 | 🔴 Essential | ✅ Available | ~3–5 € | Pushrods / linkage wire for servos (check Ø 1.2–1.5 mm) |
| 10 | **Foam Mounting Pad** (×2) | 2 | 🔴 Essential | ✅ Available | ~4–6 € | Vibration damping for FC and GPS |
| 11 | **Heat Shrink Tubing** (×3) | 3 | 🔴 Essential | ✅ Available | ~3–5 € | Cable insulation, motor wires, power leads |
| 12 | **Screws and Mounting Kit** | 1 | 🔴 Essential | ✅ Available | ~6–9 € | M3/M2 screws and nuts (verify sizes — see lab request email) |
| 13 | **Servo Horn** (8 remaining) | 8 | 🔴 Essential | ⚠️ Limited | ~3–5 € | Control surface linkage — need 3, verify size for EMAX ES08MA II |
| 14 | **PLA Filament — eSUN PLA+ Orange** (1 kg) | 1 | 🟡 Useful | ✅ Available | ~10–15 € | Fit-check prints before committing to LW-PLA |
| 15 | **PLA Filament — Super-Filament PLA PRO White** (1 kg) | 1 | 🟡 Useful | ✅ Available | ~10–15 € | Fit-check prints (backup to eSUN) |
| 16 | **Jumper Wire** (~50 remaining) | ~50 | 🟡 Useful | ⚠️ Limited | ~3–5 € | Prototyping / bench testing sensor payload |
| 17 | **Breadboard** (2 remaining) | 2 | 🟡 Useful | ⚠️ Limited | ~3–5 € | Sensor payload prototyping before final perfboard build |
| 18 | **GPS Module — SparkFun GPS-15193** (u-blox M10) | 1 | 🟡 Useful | ✅ Available | ~43–55 € | Potential substitute for Matek M10Q-5883 — verify connector & compass |
| 19 | **Male / Female Header Pin Strips** | >5 | 🟡 Useful | ✅ Available | ~2–3 € | Perfboard wiring, sensor breakout connections |
| 20 | **2-Pin Header Connectors** (×17) | 17 | 🟡 Useful | ✅ Available | ~2–3 € | Power connectors on sensor tray |
| 21 | **JST-PH 2-pin Connectors** (>15) | >15 | 🟡 Useful | ✅ Available | ~3–5 € | Power leads for sensors (note: JST-SH 4-pin for I²C still needed separately) |
| 22 | **Alligator Clips** (×4) | 4 | 🟡 Useful | ✅ Available | ~2–3 € | Bench testing, probing power rails |
| 23 | **Plastic Standoffs** (×5) | 5 | 🟡 Useful | ✅ Available | ~2–3 € | PCB / perfboard mounting inside nose bay |
| 24 | **Tact Switch** (9 remaining) | 9 | 🟡 Useful | ⚠️ Limited | ~1–2 € | Payload MCU reset button on perfboard |
| 25 | **Mini Screwdrivers** (3 remaining) | 3 | 🟡 Useful | ⚠️ Limited | ~5–8 € | FC and GPS mounting screws |
| 26 | **Allen Keys** (×2) | 2 | 🟡 Useful | ✅ Available | ~3–5 € | Motor mount, boom mount bolts |
| 27 | **Mini Wrenches** (×4) | 4 | 🟡 Useful | ✅ Available | ~3–5 € | Nut tightening |
| 28 | **Box Cutter** (×2) | 2 | 🟡 Useful | ✅ Available | ~2–3 € | Trimming printed parts, cutting foam tape |
| 29 | **Pliers** | 1 | 🟡 Useful | ✅ Available | ~3–5 € | Wire bending, pushrod adjustment |
| 30 | **Helping Hands with Magnifier** | 1 | 🟡 Useful | ✅ Available | ~5–8 € | Soldering small connectors (JST-SH, SMD) |
| 31 | **Rectifier Diodes** (×5) | 5 | 🟢 Nice-to-have | ✅ Available | ~1–2 € | Reverse polarity protection on sensor power input |
| 32 | **Transistors** (×5) | 5 | 🟢 Nice-to-have | ✅ Available | ~1–2 € | Switching / level shifting if needed |
| 33 | **ADS1115 ADC Module** (Texas Instruments) | 1 | 🟢 Nice-to-have | ✅ Available | ~5–8 € | Could add analog sensor channel in future |
| 34 | **DHT11 Temp/Humidity Sensor** | 1 | 🟢 Nice-to-have | ✅ Available | ~2–3 € | Redundant T/RH (SCD41 is far more accurate) |
| 35 | **Arduino Nano 33 IoT** | 1 | 🟢 Nice-to-have | ✅ Available | ~15–20 € | Alternative payload MCU for prototyping only (no UART MAVLink2 at 115200 reliably) |
| 36 | **D1 Mini ESP8266** (×3) | 3 | 🟢 Nice-to-have | ✅ Available | — | Not sufficient for payload MCU (no I²C + UART + MAVLink simultaneously) |
| 37 | **STM32 Dev Board** | 1 | 🟢 Nice-to-have | ✅ Available | — | Could be used for FC parameter testing on bench |
| 38 | **Ultrasonic Sensor HC-SR04** (2 remaining) | 2 | 🟢 Nice-to-have | ⚠️ Limited | — | Not needed for this project |
| 39 | **Hot Glue Gun** | 1 | 🟢 Nice-to-have | ❌ Unavailable | — | Would be useful for cable management — not available |
| 40 | **Brass Standoffs** | 1 | 🟢 Nice-to-have | ❌ Unavailable | — | Would be useful for PCB mounting — not available; use plastic standoffs instead |
| 41 | **MicroSD Cards** (64 GB / 32 GB) | 0 | ⚫ Not needed | ❌ Unavailable | — | FC has its own SD slot; we supply our own card |
| 42 | **Jetson Nano** (17 remaining) | 17 | ⚫ Not needed | ⚠️ Limited | — | Overkill for payload MCU; XIAO ESP32-S3 is sufficient |
| 43 | **Relay Modules, Water Pumps, NFC, Displays, etc.** | various | ⚫ Not needed | various | — | Unrelated to UAV project |

---

## Summary

| Category | Items from Lab | Est. Total Saved |
|:--|:--|:--|
| 3D printing infrastructure | Printer, PLA filament (fit checks) | ~10–15 € |
| Adhesives & mechanical | CA glue, Velcro, steel wire, foam tape, screws | ~20–32 € |
| Electronics — passives | Caps (100µF, 100nF), resistors (4.7kΩ), header pins | ~8–12 € |
| Electronics — connectors | JST-PH 2-pin, Dupont kit, header strips | ~15–21 € |
| Tools | Soldering station, crimp tool, hand tools, helping hands | ~60–90 € |
| Prototyping | Breadboard, jumper wires, tact switches, alligator clips | ~10–15 € |
| Potential GPS substitute | SparkFun GPS-15193 (if compatible) | ~43–55 € |
| **Total (without GPS)** | | **~123–185 €** |
| **Total (with GPS substitute)** | | **~166–240 €** |

> **Action items before ordering:**
> 1. Confirm M3/M2 screw sizes in the Screws and Mounting Kit → see [`outreach/cps_lab_request.md`](../outreach/cps_lab_request.md)
> 2. Verify SparkFun GPS-15193 connector type and compass chip
> 3. Check servo horn size compatibility with EMAX ES08MA II
> 4. Check steel wire diameter (need Ø 1.2–1.5 mm)
> 5. Confirm JST-SH 4-pin availability (likely not in lab — buy separately)
