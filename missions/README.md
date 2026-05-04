# Missions

This folder contains Mission Planner waypoint files (`.waypoints`) for AirTUM survey flights.

---

## Mission Types

### Type A — Area Survey (Lawnmower Grid)

**Purpose:** Horizontal pollution mapping over a defined area.

**Settings:**
- Altitude: 80 m AGL (constant)
- Line spacing: 200 m
- Coverage: ~1 km × 1 km
- Estimated flight time: ~15 min

**How to create in Mission Planner:**
1. Flight Plan → Auto WP → Survey (Grid)
2. Draw the survey polygon on the map
3. Set altitude 80 m, spacing 200 m, angle 0°
4. Click **Accept** → save as `survey_area_YYYYMMDD.waypoints`

---

### Type B — Vertical Profile

**Purpose:** Measure how pollutant concentrations change with altitude (boundary-layer profiling).

**Settings:**
- Loiter circles at: 30, 60, 90, 120, 150 m AGL
- 3 min per altitude level (loiter radius 40 m)
- Estimated flight time: ~20 min

**How to create:**
1. Place a LOITER_TIME waypoint at each altitude above the same GPS coordinate
2. Set loiter time = 180 s, radius = 40 m at each waypoint

---

### Type C — Point-to-Point Transect

**Purpose:** Compare upwind vs. downwind concentrations relative to a pollution source.

**Settings:**
- Two waypoints ~1 km apart, aligned with prevailing wind
- Altitude: 50 m AGL
- Fly the transect 3× for averaging

---

## Waypoint File Naming Convention

```
<type>_<location>_<YYYYMMDD>.waypoints

Examples:
  survey_campus_20260510.waypoints
  profile_campus_20260510.waypoints
  transect_campus_20260510.waypoints
```

---

## Loading a Mission

1. Open Mission Planner → **Flight Plan** tab
2. Right-click on map → **File** → **Load WP File**
3. Select the `.waypoints` file
4. Review the mission on the map
5. Click **Write WPs** to upload to the aircraft
