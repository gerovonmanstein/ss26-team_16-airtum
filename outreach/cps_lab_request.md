# AirTUM — TUM CPS Lab Asset Request

Full BOM with lab availability → [`docs/hardware_list.md`](../docs/hardware_list.md)

---

## E-Mail — TUM CPS Module Tutors

**To:** \[CPS module tutor email\]
**Subject:** Team 16 (AirTUM) — Lab Material Availability & Questions

---

Hi,

we are Team 16 (AirTUM) from the Cyber-Physical Systems & Robotics course (SS 2026). We are building an autonomous fixed-wing UAV with an air quality sensor payload. We have cross-referenced the CPS Laboratory Assets list (v2) against our BOM and would like to confirm what we can use from the lab — and clarify a few open points before we place orders.


**Items we would like to use from the lab:**

- Anycubic Kobra Neo (3D printer) — printing all airframe parts in LW-PLA and PETG, approx. 20–30 h total print time
- Standard PLA (eSUN PLA+ Orange / Super-Filament PLA PRO White) — fit-check prints before committing to LW-PLA, approx. 50–100 g
- CA glue (Super Glue TEDi) — bonding fuselage segments and wing parts, 1 tube
- Hook-and-Loop tape (Blooven) — battery retention strap inside fuselage, 2 pcs
- Servo horns — control surface linkage (ailerons, elevator), 3 pcs
- Steel wire — pushrods / linkage wire for servos (Ø 1.2–1.5 mm needed), 3 × approx. 200 mm
- Foam mounting pad — vibration damping for FC and GPS, 1–2 pcs
- Electrolytic capacitors (100 µF, need ≥16 V rating) — bulk capacitors on 5 V rail, 2 pcs
- Ceramic capacitors (100 nF) — decoupling capacitors for sensor power supply, 5 pcs
- Resistor kit (BOJACK) — I²C pull-up resistors (4.7 kΩ confirmed in kit), 4 pcs
- Jumper wires — prototyping / bench testing, approx. 20 pcs
- Soldering iron, solder wire, desoldering pump — cable assembly, connectors, SMD components
- Tools (Allen keys, pliers, screwdrivers, box cutter, helping hands, Dupont crimp kit, heat shrink)


**Open questions — please confirm:**

1. Screws & nuts (Screws and Mounting Kit)
   We need: 17x M3 screws (M3x6, M3x8, M3x10, M3x12), 4x M3 nuts, 6x M2x8 pan-head screws, 4x M2x5 pan-head screws.
   Are these sizes included in the kit?

2. SparkFun GPS-15193 (u-blox M10)
   We are planning to use a Matek M10Q-5883 (GPS + compass). The SparkFun module also uses a u-blox M10 and could potentially substitute.
   What connector does it use (JST-GH 4-pin / 6-pin)? Does it have an integrated compass (e.g. QMC5883L or IST8310)?

3. Perfboard / stripboard
   For the final sensor payload build we need a small perfboard (approx. 50 x 30 mm). We will use the lab breadboards for prototyping.
   Is any perfboard available in the lab, or should we purchase it?

4. JST-SH 4-pin cables
   Our I2C sensors (SCD41, BME680, SGP41) use JST-SH 1.0 mm 4-pin connectors. The inventory lists JST-PH 2-pin connectors — that is a different format.
   Are any JST-SH 1.0 mm 4-pin cables or connectors available in the lab?


Thanks a lot for your support! Your answers will help us finalise our order list and avoid buying things we already have access to.

Best regards,
Gero von Manstein

Team 16 — AirTUM
TUM Campus Heilbronn, Cyber-Physical Systems & Robotics, SS 2026

---

## Change Log

- **2026-07-04** — Sensor rename: BME688 → **BME680** in question 4. Note: if this email was already sent to the tutors with "BME688," this edit only corrects the repo copy — it doesn't resend anything. Full reasoning in `docs/architecture.md`'s Change Log.
