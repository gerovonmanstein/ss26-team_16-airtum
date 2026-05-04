# AirTUM — TUM CPS Lab Asset Request

Draft email to the CPS module tutors to confirm availability of lab assets and clarify ⚠️ Check items before we place orders.

Full BOM with lab availability column → [`docs/hardware_list.md`](../docs/hardware_list.md)

---

## Draft E-Mail — TUM CPS Module Tutors

**To:** \[CPS module tutor email\]
**Subject:** Team 16 (AirTUM) — Lab Material Availability & Questions

---

Hi,

we are Team 16 (AirTUM) from the Cyber-Physical Systems & Robotics course (SS 2026). We are building an autonomous fixed-wing UAV with an air quality sensor payload. We have cross-referenced the CPS Laboratory Assets list (v2) against our BOM and would like to confirm what we can use from the lab — and clarify a few open points before we place orders.

---

### Items we would like to use from the lab

| Item | Purpose in our project | Qty needed |
|---|---|---|
| **Anycubic Kobra Neo** (3D printer) | Printing all airframe parts (fuselage, wings, tail, sensor nose) in LW-PLA and PETG | ~20–30 h print time |
| **Standard PLA** (eSUN PLA+ Orange / Super-Filament PLA PRO White) | Fit-check prints before committing to LW-PLA | ~50–100 g |
| **CA glue** (Super Glue TEDi, 2 pcs) | Bonding fuselage segments and wing parts | 1 tube |
| **Hook-and-Loop tape** (Blooven, 12 pcs) | Battery retention strap inside fuselage | 2 pcs |
| **Servo horns** (8 remaining) | Control surface linkage (ailerons, elevator) | 3 pcs |
| **Steel wire** | Pushrods / linkage wire for servos (Ø 1.2–1.5 mm needed) | 3 × ~200 mm |
| **Foam mounting pad** (2 pcs) | Vibration damping for FC and GPS | 1–2 pcs |
| **Electrolytic capacitors** (10 pcs, 100 µF) | Bulk capacitors on 5 V rail (need ≥16 V rating) | 2 pcs |
| **Ceramic capacitors** (>15 pcs, 100 nF) | Decoupling capacitors for sensor power supply | 5 pcs |
| **Resistor kit** (BOJACK, 25 values, 1000 pcs) | I²C pull-up resistors (4.7 kΩ confirmed in kit) | 4 pcs |
| **Jumper wires** (~50 remaining) | Prototyping / bench testing | ~20 pcs |
| **Soldering iron, solder wire, desoldering pump** | Cable assembly, connectors, SMD components | — |
| **Tools** (Allen keys, pliers, screwdrivers, box cutter, helping hands, Dupont crimp kit, heat shrink) | Assembly, mounting, cable management | — |

---

### Open questions — please confirm

**1. Screws & nuts (Screws and Mounting Kit)**
We need the following sizes:
- **17× M3 screws** (various lengths: M3×6, M3×8, M3×10, M3×12) — fuselage assembly and FC mounting
- **4× M3 nuts** — boom mount
- **6× M2×8 pan-head screws** — sensor nose halves
- **4× M2×5 pan-head screws** — SPS30 sensor mount

→ Are these sizes included in the Screws and Mounting Kit?

**2. SparkFun GPS-15193 (u-blox M10)**
The inventory lists a SparkFun GPS-15193 (1 pc). We are planning to use a Matek M10Q-5883 (GPS + compass). The SparkFun module also uses a u-blox M10 and could potentially substitute.

→ What connector does the SparkFun module use (JST-GH 4-pin / 6-pin)? Does it have an integrated compass (e.g. QMC5883L or IST8310)?

**3. Perfboard / stripboard**
For the final sensor payload build we need a small perfboard (~50 × 30 mm). The lab has breadboards (2 remaining) which we will use for prototyping.

→ Is any perfboard available in the lab, or should we purchase it ourselves?

**4. JST-SH 4-pin cables**
Our I²C sensors (SCD41, BME688, SGP41) use JST-SH 1.0 mm 4-pin connectors. The inventory lists JST-PH 2-pin connectors — that is a different format.

→ Are any JST-SH 1.0 mm 4-pin cables or connectors available in the lab?

---

Thanks a lot for your support! Your answers will help us finalise our order list and avoid buying things we already have access to.

Best regards,
Gero von Manstein

Team 16 — AirTUM
TUM Campus Heilbronn, Cyber-Physical Systems & Robotics, SS 2026
