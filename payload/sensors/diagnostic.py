#!/usr/bin/env python3
"""
AirTUM — Boot-Time Sensor Diagnostic (Raspberry Pi 5)

Runs once at boot (before sensor_logger.py starts — see
systemd/sensor-diagnostic.service) and checks that the sensor payload is
actually alive: I2C sensors respond at their expected addresses, and the
Geiger GPIO pin can be claimed without error.

This is a LOCAL check only — it writes a JSON status file on the Pi and
exits non-zero on failure (so systemd/journalctl show it clearly). It does
NOT get this result to the ground station yet. That's tracked as a
separate, not-yet-scoped issue: getting this status onto the ground laptop
before flight, and gating flight clearance on it, needs its own design
(radio link vs. on-hotspot SSH check vs. something else) — see the
"pre-flight gate" and "radio transmission" issues filed alongside this.

Exit codes:
  0 — all sensors present / GPIO claimable
  1 — one or more checks failed (see status file / stdout for detail)

Usage:
    python3 diagnostic.py
    python3 diagnostic.py --status-file /home/air/sensor_data/diagnostic.json
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_STATUS_FILE = Path.home() / "sensor_data" / "diagnostic.json"
GEIGER_PIN = 24

# I2C addresses currently documented in docs/architecture.md
# Value may be a single address or a tuple of acceptable addresses.
EXPECTED_I2C = {
    "SPS30": 0x69,
    "SCD41": 0x62,
    "BME680": (0x76, 0x77),  # 0x76 = SDO->GND (GY boards), 0x77 = Adafruit default
    "SGP41": 0x59,
}


def scan_i2c_bus(bus: int = 1) -> set[int]:
    """Returns the set of I2C addresses that ACK'd on the given bus.

    Prefers smbus2 (no external dependency on i2c-tools); falls back to
    parsing `i2cdetect -y <bus>` if smbus2 isn't available.
    """
    found = set()
    try:
        import smbus2

        bus_obj = smbus2.SMBus(bus)
        for addr in range(0x03, 0x78):
            try:
                bus_obj.read_byte(addr)
                found.add(addr)
            except OSError:
                continue
        bus_obj.close()
        return found
    except ImportError:
        pass

    try:
        out = subprocess.run(
            ["i2cdetect", "-y", str(bus)], capture_output=True, text=True, timeout=10
        ).stdout
        for line in out.splitlines()[1:]:
            parts = line.split(":", 1)
            if len(parts) != 2:
                continue
            for token in parts[1].split():
                if token != "--":
                    try:
                        found.add(int(token, 16))
                    except ValueError:
                        pass
    except (FileNotFoundError, subprocess.SubprocessError):
        pass
    return found


def check_geiger_gpio(pin: int) -> tuple[bool, str]:
    """Confirms the Geiger GPIO pin can be claimed as an input.

    Does NOT require an actual pulse during the check window — background
    radiation CPM is low enough (roughly one pulse every few seconds) that
    a short window can easily see zero pulses with a perfectly healthy
    sensor. Absence of a pulse is not treated as failure; failure to claim
    the pin (wiring/driver problem) is.
    """
    try:
        from gpiozero import Button

        btn = Button(pin, pull_up=True)
        btn.close()
        return True, f"GPIO{pin} claimable as input"
    except Exception as exc:  # noqa: BLE001
        return False, (
            f"GPIO{pin} could not be claimed: {exc}. "
            f"On a Pi 5, confirm `lgpio` is installed — old RPi.GPIO does not "
            f"support the Pi 5's RP1 GPIO chip."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="AirTUM boot-time sensor diagnostic")
    parser.add_argument("--status-file", type=Path, default=DEFAULT_STATUS_FILE)
    parser.add_argument("--i2c-bus", type=int, default=1)
    args = parser.parse_args()

    present = scan_i2c_bus(args.i2c_bus)

    results = {}
    all_ok = True
    for name, addr in EXPECTED_I2C.items():
        addrs = addr if isinstance(addr, tuple) else (addr,)
        ok = any(a in present for a in addrs)
        addr_str = "/".join(hex(a) for a in addrs)
        results[name] = {"address": addr_str, "detected": ok}
        all_ok = all_ok and ok
        print(f"[{'OK' if ok else 'FAIL'}] {name} at {addr_str} on I2C bus {args.i2c_bus}")

    geiger_ok, geiger_msg = check_geiger_gpio(GEIGER_PIN)
    results["Geiger"] = {"gpio_pin": GEIGER_PIN, "gpio_claimable": geiger_ok, "detail": geiger_msg}
    all_ok = all_ok and geiger_ok
    print(f"[{'OK' if geiger_ok else 'FAIL'}] Geiger — {geiger_msg}")

    status = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "all_ok": all_ok,
        "results": results,
    }

    args.status_file.parent.mkdir(parents=True, exist_ok=True)
    args.status_file.write_text(json.dumps(status, indent=2))
    print(f"\nStatus written to {args.status_file}")
    print("PASS — all checks OK" if all_ok else "FAIL — see above, do not fly until resolved")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
