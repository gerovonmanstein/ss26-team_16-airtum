# CAD — Sensor-Bay Nose

This folder contains the AirTUM-specific CAD files for the modified sensor-bay nose.
The stock Flightory Lark nose is replaced with a PETG sensor-bay nose that houses the full air-quality sensor stack.

For the full design rationale, modification steps, and print settings see [`docs/nose_modification.md`](../../docs/nose_modification.md).

---

## Starting Point — Stock Nose Files

The original Lark nose STL/STEP files are in `3d_models/`:

| File | Description |
|---|---|
| [`3d_models/STL/FUSELAGE/NOSE.STL`](../../3d_models/STL/FUSELAGE/NOSE.STL) | Stock nose — baseline for modification |
| [`3d_models/STL/FUSELAGE/NOSE CLEAN.STL`](../../3d_models/STL/FUSELAGE/NOSE%20CLEAN.STL) | Stock nose without antenna cutouts — preferred base |
| [`3d_models/STL/FUSELAGE/NOSE TOP 1 ANTENNA.STL`](../../3d_models/STL/FUSELAGE/NOSE%20TOP%201%20ANTENNA.STL) | Nose top with single antenna slot |
| [`3d_models/STL/FUSELAGE/NOSE TOP 2 ANTENNAS.STL`](../../3d_models/STL/FUSELAGE/NOSE%20TOP%202%20ANTENNAS.STL) | Nose top with dual antenna slots |
| [`3d_models/STEP/NOSE CLEAN.STEP`](../../3d_models/STEP/NOSE%20CLEAN.STEP) | Editable STEP — use this as the base in FreeCAD / Fusion 360 |
| [`3d_models/STEP/NOSE TOP 2 ANTENNAS.STEP`](../../3d_models/STEP/NOSE%20TOP%202%20ANTENNAS.STEP) | Editable STEP for antenna-top variant |

> **Use `NOSE CLEAN.STEP` as the starting point** for the sensor-bay modification — it has the cleanest geometry with no pre-cut holes.

---

## AirTUM Modified Nose Files

These files will be added here once the design is finalised after the first test-print iteration.

| File | Description |
|---|---|
| `nose_left.step` | Left nose half — STEP (for CAD editing) |
| `nose_right.step` | Right nose half — STEP |
| `sensor_tray.step` | Removable sensor tray — STEP |
| `nose_left.stl` | Left nose half — STL (ready to slice) |
| `nose_right.stl` | Right nose half — STL (ready to slice) |
| `sensor_tray.stl` | Sensor tray — STL (ready to slice) |

---

## Quick Print Reference

| Part | Material | Layer height | Infill | Est. time |
|---|---|---|---|---|
| Nose left half | PETG | 0.2 mm | 20 % gyroid | ~3 h |
| Nose right half | PETG | 0.2 mm | 20 % gyroid | ~3 h |
| Sensor tray | PETG | 0.15 mm | 30 % gyroid | ~1.5 h |

- Print nose halves **split-face down** (flat mating surface on the bed)
- Supports needed only for the inlet port lips
- Install M2 heat-set inserts (OD 3.5 mm, H 4 mm) with a soldering iron at 200 °C after printing
