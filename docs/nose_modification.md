# AirTUM — Nose Bay Modification Guide

---

## 1. Overview

The stock Flightory Lark nose is a solid aerodynamic fairing that houses only the motor firewall and battery bay access. We replace it with a **split sensor-bay nose** that accommodates the full air-quality sensor stack while preserving the original aerodynamic profile.

```
Stock nose:                    AirTUM sensor-bay nose:
┌──────────────┐               ┌──────────────┐
│  Motor       │               │  Motor       │
│  Firewall    │               │  Firewall    │
│              │               │  ┌────────┐  │
│  (empty)     │    ──────►    │  │Sensor  │  │
│              │               │  │ Tray   │  │
│              │               │  └────────┘  │
│  Solid LW-PLA│               │  Inlet ports │
└──────────────┘               └──────────────┘
```

---

## 2. Design Requirements

| Requirement | Value |
|---|---|
| External profile | Identical to stock (same length, same fuselage join cross-section) |
| Internal volume | ≥ 60 × 40 × 30 mm usable sensor cavity |
| Air inlet | 4× Ø3 mm side ports at 90° spacing, 30 mm from tip |
| Cable routing | 1× Ø8 mm channel through firewall to FC bay |
| Access | Left/right split, M2×8 screws, tool-free sensor tray removal |
| Material | PETG (dimensional stability, handling durability) |
| Weight | ≤ 30 g printed |

---

## 3. CAD Design Approach

### 3.1 Starting Point

1. Download the original Lark nose STL from [flightory.com/product/lark/](https://flightory.com/product/lark/)
2. Import into **FreeCAD** (free, open-source) or Fusion 360
3. Use the external surface as a reference shell

### 3.2 Modification Steps

**Step 1 — Shell the nose**
- Offset the outer surface inward by 1.5 mm to create the shell wall
- Maintain the motor firewall geometry exactly (motor bolt pattern, prop clearance)

**Step 2 — Create the sensor cavity**
- Boolean-subtract a 62 × 42 × 32 mm rectangular pocket from the interior
- Position: centred laterally, 10 mm aft of the nose tip, 5 mm above the centreline
- Round all interior corners to R2 mm for printability

**Step 3 — Add air inlet ports**
- 4× Ø3.2 mm through-holes at 90° spacing around the nose circumference
- Located 30 mm aft of the nose tip (away from the stagnation point)
- Angle inlets 15° rearward to reduce dynamic pressure ingestion
- Add a 0.5 mm lip around each inlet for mesh retention

**Step 4 — Cable channel**
- Ø8 mm channel from sensor cavity through the motor firewall
- Route along the bottom of the fuselage to avoid the battery bay
- Add a 1 mm chamfer at both ends to prevent cable chafing

**Step 5 — Split line**
- Split the nose into left and right halves along the vertical centreline
- Add 3× M2 boss pairs (OD 5 mm, depth 4 mm) for M2×8 screws
- Add a 0.3 mm alignment pin/socket at nose tip and firewall join

**Step 6 — Sensor tray**
- Separate removable tray: 58 × 38 × 28 mm
- 4× M2 mounting holes for sensors
- Snap-fit retention tabs on left/right sides
- Cable tie slots for wire management

### 3.3 Sensor Placement on Tray

```
Top view of sensor tray (58 × 38 mm):

┌──────────────────────────────────────────┐
│  ┌──────────────────────────────────┐    │
│  │  SPS30 (41×41 mm)                │    │
│  │  Fan inlet facing FORWARD        │    │
│  │  (toward nose tip / air inlets)  │    │
│  └──────────────────────────────────┘    │
│                                          │
│  ┌──────┐  ┌──────┐  ┌──────┐           │
│  │SCD41 │  │BME680│  │SGP41 │           │
│  │(I²C) │  │(I²C) │  │(I²C) │           │
│  └──────┘  └──────┘  └──────┘           │
│                                          │
│  ┌──────────────────────────────────┐    │
│  │  XIAO ESP32-S3 (PCB)             │    │
│  │  USB-C accessible from right     │    │
│  └──────────────────────────────────┘    │
└──────────────────────────────────────────┘
                 ▲ FORWARD (nose tip)
```

> **Note:** Orient the SPS30 so its fan inlet faces the air inlet ports. The SCD41, BME680, and SGP41 should be positioned away from the SPS30 fan exhaust to avoid recirculation. (BME680 renamed from BME688 — see Change Log at the bottom of this file.)

---

## 4. Print Settings

### Nose Shell Halves (PETG)

| Parameter | Value |
|---|---|
| Material | PETG |
| Nozzle temp | 235–245 °C |
| Bed temp | 70–80 °C |
| Layer height | 0.2 mm |
| Perimeters / walls | 3 |
| Infill | 20 % gyroid |
| Supports | Yes — for inlet port lips only |
| Orientation | Split face down (flat on bed) |
| Estimated print time | ~3 h per half |
| Estimated weight | ~12 g per half |

### Sensor Tray (PETG)

| Parameter | Value |
|---|---|
| Material | PETG |
| Layer height | 0.15 mm (finer for M2 boss accuracy) |
| Perimeters / walls | 4 |
| Infill | 30 % gyroid |
| Supports | None needed |
| Orientation | Flat side down |
| Estimated print time | ~1.5 h |
| Estimated weight | ~4 g |

---

## 5. Post-Print Steps

1. **Remove supports** from inlet port lips with flush cutters
2. **Test-fit** the two halves dry — check alignment pins engage cleanly
3. **Install M2 heat-set inserts** (OD 3.5 mm, H 4 mm) in the boss holes using a soldering iron at 200 °C
4. **Cut stainless steel mesh** (0.3 mm wire, 0.5 mm aperture) into 4× Ø5 mm circles; CA-glue over each inlet port from the inside
5. **Drill cable channel** to final diameter with a 8 mm drill bit if printed slightly undersized
6. **Test-fit sensor tray** — snap tabs should engage with light finger pressure
7. **Route cables** through the firewall channel; use a silicone grommet (Ø8 mm OD, Ø5 mm ID) to seal

---

## 6. Assembly Sequence

```
1. Install sensors on tray
   ├── SPS30: M2×5 screws × 2
   ├── SCD41: double-sided foam tape (3 mm)
   ├── BME680: double-sided foam tape (3 mm)
   └── SGP41: double-sided foam tape (3 mm)

2. Solder / connect sensor wiring to XIAO ESP32-S3 breakout PCB

3. Route cable bundle through firewall channel

4. Snap sensor tray into right nose half

5. Close left nose half; insert M2×8 screws × 3

6. Connect cable bundle to FC UART2 and 5V/GND pads

7. Attach nose assembly to fuselage with original Lark nose screws
```

---

## 7. Aerodynamic Considerations

### Inlet Port Placement

The inlet ports are placed at **30 mm aft of the nose tip** and on the **sides** (not top/bottom) for two reasons:

1. **Avoid stagnation point:** The nose tip is the stagnation point at cruise speed. Static pressure there is elevated by ~½ρv² ≈ 120 Pa at 14 m/s, which would bias the BME680 pressure reading and force high-velocity air into the SPS30 (exceeding its 0.1 m/s max inlet velocity spec).

2. **Avoid prop wash:** The bottom of the nose is in the prop wash zone. Side inlets sample cleaner freestream air.

### Inlet Velocity Reduction

At 14 m/s cruise, the side inlet velocity must be reduced to < 0.1 m/s for the SPS30. The 4× Ø3 mm inlets provide a total area of ~28 mm². The SPS30 internal fan draws ~0.3 L/min = 5000 mm³/s. Inlet velocity = 5000/28 ≈ 180 mm/s = 0.18 m/s — acceptable.

The 15° rearward angle of the inlets further reduces the effective dynamic pressure component by cos(15°) ≈ 0.97 — negligible, but the angled lip prevents rain ingestion.

### Weight and Balance

The Lark manual specifies CG at **66 mm from the wing leading edge** (root chord 210 mm, MAC 195 mm → ~33.8 % MAC).

The sensor payload (~47 g total) is located in the nose, **forward of the CG**. This will shift the CG forward by approximately:

```
Δ_CG = (47 g × d_nose_to_CG) / AUW
     ≈ (47 × 120 mm) / 1300 g
     ≈ 4.3 mm forward
```

Compensate by moving the battery **4–5 mm rearward** from the stock position. Verify CG at **66 mm from the leading edge** before first flight.

---

## 8. Recommended Tools & Materials

| Item | Purpose |
|---|---|
| FreeCAD 0.21+ or Fusion 360 | CAD modification |
| Bambu Lab / Prusa / Creality printer | PETG printing |
| M2 heat-set insert kit | Boss inserts |
| Soldering iron with flat tip | Heat-set inserts |
| Stainless mesh (0.3 mm wire) | Inlet filters |
| Silicone grommet Ø8/5 mm | Cable seal |
| Thick CA glue + activator | Mesh bonding |
| M2×8 pan-head screws × 6 | Nose halves |
| M2×5 pan-head screws × 4 | SPS30 mount |
| 3 mm double-sided foam tape | Small sensor mount |

---

## 9. Files in `cad/nose_bay/`

| File | Description |
|---|---|
| `nose_left.step` | Left nose half (STEP, for CAD editing) |
| `nose_right.step` | Right nose half (STEP) |
| `sensor_tray.step` | Removable sensor tray (STEP) |
| `nose_left.stl` | Left nose half (STL, ready to slice) |
| `nose_right.stl` | Right nose half (STL, ready to slice) |
| `sensor_tray.stl` | Sensor tray (STL, ready to slice) |
| `assembly.step` | Full assembly for reference |

> **Note:** CAD files will be added to this repository once the design is finalised after the first test print iteration.

---

## Change Log

- **2026-07-04** — Sensor rename: BME688 → **BME680** (sensor tray diagram and placement note). Flagged for the hardware team to confirm against the physical part — full reasoning in `docs/architecture.md`'s Change Log.
