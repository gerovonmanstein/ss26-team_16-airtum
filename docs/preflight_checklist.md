# AirTUM — Pre-Flight Checklist

Complete this checklist before every flight. Do not arm the aircraft until all items are checked.

---

## 1. Before Leaving for the Field

- [ ] Battery fully charged (4S LiPo ≥ 16.6 V)
- [ ] Spare battery charged
- [ ] Laptop with Mission Planner installed and SiK radio driver loaded
- [ ] `.waypoints` mission file prepared and reviewed
- [ ] Weather checked: wind < 8 m/s, no rain, visibility > 500 m
- [ ] Flight area checked: no NOTAMs, no temporary restrictions
- [ ] EU UAS operator ID card present

---

## 2. Airframe Inspection

- [ ] All printed parts intact — no cracks, delamination, or stress marks
- [ ] Wing spars fully seated and locked
- [ ] Tail boom secure, no play
- [ ] Control surfaces move freely, no binding
- [ ] Nose bay screws tight; sensor tray snap-fit engaged
- [ ] Propeller tight on motor shaft, no chips or cracks
- [ ] All servo linkages connected and lock-nuts tight

---

## 3. Electronics

- [ ] Battery connector secure (XT30), no damaged pins
- [ ] All servo connectors seated on FC
- [ ] GPS antenna unobstructed, facing up
- [ ] SiK telemetry radio antenna attached
- [ ] ELRS RX antenna oriented correctly (perpendicular to fuselage)
- [ ] Sensor MCU USB-C port accessible (for firmware update if needed)

---

## 4. Ground Station

- [ ] Mission Planner connected to aircraft via SiK radio
- [ ] GPS fix acquired (≥ 8 satellites, HDOP < 2.0)
- [ ] Artificial horizon level on bench
- [ ] **NVAL sensor data visible** in Status tab (PM2_5, CO2_PPM, etc.)
- [ ] Battery voltage shown correctly in HUD
- [ ] Geofence uploaded and active
- [ ] Mission waypoints uploaded and verified on map
- [ ] RTL altitude set ≥ 50 m AGL

---

## 5. RC Transmitter

- [ ] Transmitter on, bound to aircraft (ELRS link quality > 95 %)
- [ ] Flight mode switch: position 1 = MANUAL, position 2 = FBWA, position 3 = AUTO
- [ ] Throttle cut / arming switch functional
- [ ] Control surface directions correct (stick right → right aileron up)
- [ ] Throttle response correct in MANUAL mode (bench test, prop removed)

---

## 6. Final Checks Before Launch

- [ ] Area clear of people within 30 m
- [ ] Safety observer in position with clear view of flight area
- [ ] Aircraft in MANUAL mode, disarmed
- [ ] Arm aircraft (hold rudder full right for 3 s or use GCS arm button)
- [ ] Throttle up briefly — motor spins, no vibration
- [ ] Switch to FBWA — verify stabilisation responds to hand-tilt
- [ ] Switch back to MANUAL for hand launch

---

## 7. After Landing

- [ ] Disarm immediately after landing
- [ ] Check battery voltage (should be ≥ 14.8 V / 3.7 V per cell)
- [ ] Inspect airframe for damage
- [ ] Download `.bin` log from SD card
- [ ] Run `parse_log.py` to verify sensor data was recorded
