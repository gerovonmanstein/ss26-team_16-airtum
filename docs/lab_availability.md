# AirTUM — Hardware Needs vs. TUM CPS Module Lab Assets

Cross-reference of our [full BOM](hardware_list.md) against the **CPS Laboratory Assets (v2, April 2026)** — the equipment inventory provided by the TUM module tutors for use during the course.

> These assets are available through the **TUM CPS module lab** (managed by the tutors), not through any external makerspace.

Items marked ✅ **Lab** can be used from the TUM CPS module lab — **do not purchase these**.
Items marked 🔲 **Buy** must be purchased (or sourced via makerspace sponsorship — see [`outreach/makerspaces.md`](../outreach/makerspaces.md)).
Items marked ⚠️ **Check** need verification before deciding.

---

## 3D Printing

| Item | Source | Lab Asset | Notes |
|---|---|---|---|
| LW-PLA 1.75mm 1kg | 🔲 Buy | — | Lab only has standard PLA — LW-PLA is required for low weight |
| PETG 1.75mm 1kg | 🔲 Buy | — | Lab has no PETG |
| **3D Printer (FDM)** | ✅ Lab | Anycubic Kobra Neo (Available) | Use for all airframe + nose bay prints |
| Standard PLA (test prints) | ✅ Lab | eSUN PLA+ Orange (Available), Super-Filament PLA PRO White (Available) | Use for fit-checks before printing in LW-PLA |

---

## Carbon Fibre Tubes & Adhesives

| Item | Source | Lab Asset | Notes |
|---|---|---|---|
| Carbon tubes (all sizes) | 🔲 Buy | — | Not in lab inventory |
| CA glue (thick) | ✅ Lab | Super Glue — TEDi (Available, 2 pcs) | Check viscosity; thick CA preferred |
| CA activator spray | 🔲 Buy | — | Not in lab inventory |

---

## Hardware & Small Parts

| Item | Source | Lab Asset | Notes |
|---|---|---|---|
| M3 heat-set inserts | 🔲 Buy | — | Not in lab inventory |
| M3 screws assorted | ⚠️ Check | Screws and Mounting Kit (Available) | Check if M3 sizes included |
| M3 nuts | ⚠️ Check | Screws and Mounting Kit (Available) | Check if M3 included |
| Polyester hinges 25×20mm | 🔲 Buy | — | Not in lab inventory |
| Pen spring | 🔲 Buy | — | Not in lab inventory |
| Velcro battery straps | ✅ Lab | Hook and Loop Tape — Blooven (Available, 12 pcs) | Self-adhesive; check width for battery straps |
| Servo extension cables 30cm | 🔲 Buy | — | Not in lab inventory |
| Control horns | ✅ Lab | Servo Horn (Limited, 8 remaining) | Verify size compatibility with EMAX ES08MA II |
| Pushrods / linkage wire 1.2–1.5mm | ✅ Lab | Steel Wire (Available) | Check diameter |
| M2 heat-set inserts | 🔲 Buy | — | Not in lab inventory |
| M2 screws (×10) | ⚠️ Check | Screws and Mounting Kit (Available) | Check if M2 sizes included |
| Stainless steel mesh | 🔲 Buy | — | Not in lab inventory |
| Silicone grommet Ø8/5mm | 🔲 Buy | — | Not in lab inventory |
| 3mm double-sided foam tape | ✅ Lab | Foam Mounting Pad (Available, 2 pcs) | Check thickness; 2 pcs may be sufficient |
| AMS1117-3.3 LDO module | 🔲 Buy | — | Not in lab inventory |
| 100µF 16V electrolytic cap | ✅ Lab | Electrolytic Capacitor (Available, 10 pcs) | Check voltage rating |
| 100nF ceramic cap | ✅ Lab | Ceramic Capacitor (Available, >15 pcs) | ✅ Confirmed available |
| 4.7kΩ resistors (I²C pull-ups) | ✅ Lab | Resistor Kit — BOJACK 25 values 1000 pcs (Available) | ✅ 4.7kΩ included in kit |
| Heat shrink tubing | ✅ Lab | Heat Shrink Tubing (Available, 3 pcs) | For cable management |

---

## Electronics — Airframe

| Item | Source | Lab Asset | Notes |
|---|---|---|---|
| T-Motor F90 2806.5 1300KV | 🔲 Buy | — | Not in lab inventory |
| 7-inch propeller | 🔲 Buy | — | Not in lab inventory |
| SpeedyBee F405 Wing FC | 🔲 Buy | — | Not in lab inventory |
| Matek M10Q-5883 GPS + compass | ⚠️ Check | SparkFun GPS-15193 (Available, 1 pc) | SparkFun module is a u-blox M10 — may work with ArduPlane; verify connector and compass |
| EMAX ES08MA II servo (×3) | 🔲 Buy | — | Lab has servo horns but no servos |
| BLHeli-S 40A ESC | 🔲 Buy | — | Not in lab inventory |
| 4S LiPo 5000mAh | 🔲 Buy | — | Lab has only small LiPo cells (1200–2000mAh, 3.7V) — not suitable |
| ExpressLRS receiver | 🔲 Buy | — | Not in lab inventory |
| SiK 915MHz telemetry radio pair | 🔲 Buy | — | Not in lab inventory |

---

## Electronics — Sensor Payload

| Item | Source | Lab Asset | Notes |
|---|---|---|---|
| Sensirion SPS30 | 🔲 Buy | — | Not in lab inventory |
| Sensirion SCD41 | 🔲 Buy | — | Not in lab inventory |
| Bosch BME688 breakout | 🔲 Buy | — | Not in lab inventory |
| Sensirion SGP41 | 🔲 Buy | — | Not in lab inventory |
| Seeed XIAO ESP32-S3 | 🔲 Buy | — | Lab has ESP8266 D1 Mini (3 pcs) — not sufficient; buy ESP32-S3 |
| Perfboard / PCB 50×30mm | ✅ Lab | Breadboard (Limited, 2 remaining) | Use breadboard for prototyping; buy perfboard for final build |
| JST-SH 4-pin cables | ⚠️ Check | JST-PH 2-pin connectors (Available) | JST-PH ≠ JST-SH; check if SH 4-pin available separately |
| Jumper wires | ✅ Lab | Jumper Wire (Limited, ~50 remaining) | Sufficient for prototyping |

---

## Tools (all available in lab)

| Item | Lab Asset |
|---|---|
| Soldering iron | Available (2 irons + stand) |
| Solder wire | Available |
| Desoldering pump + wick | Available |
| Allen keys | Available |
| Mini wrenches | Available |
| Mini screwdrivers | Available (limited) |
| Box cutter | Available |
| Pliers | Available |
| Helping hands with magnifier | Available |
| Dupont connector crimp kit | Available |

---

## Summary

| Category | Buy | From Lab | Check/Verify |
|---|---|---|---|
| Filaments | LW-PLA, PETG | Standard PLA (test prints), 3D printer | — |
| Carbon tubes | All | — | — |
| Adhesives | CA activator | CA glue | — |
| Hardware | Inserts, hinges, spring, servo ext. cables, mesh, grommet, LDO | Velcro, servo horns, steel wire, foam tape, caps, resistors, heat shrink | M2/M3 screws from kit |
| Electronics — Airframe | Motor, ESC, FC, servos, battery, ELRS, SiK radio | — | SparkFun GPS (may substitute Matek) |
| Electronics — Payload | All 4 sensors + ESP32-S3 | Breadboard (proto), jumper wires, caps, resistors | JST-SH connectors |
| Tools | — | All tools available | — |

**Estimated savings from lab:** ~15–25 € (caps, resistors, CA glue, Velcro, servo horns, steel wire, tools)
