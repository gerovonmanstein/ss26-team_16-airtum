#!/usr/bin/env python3
"""
AirTUM — Sensor Logger (Raspberry Pi 5)

Reads the SPS30 (PM sensor, I2C) and the Geiger counter (GPIO pulse output)
and logs both to a CSV file, with console + rotating-file logging.

Hardware: Raspberry Pi 5
  SPS30   — I2C1 (SDA=GPIO2/pin3, SCL=GPIO3/pin5), address 0x69
            SEL pin: leave unconnected (I2C mode is the driver default over
            /dev/i2c-1 — do NOT ground SEL, see docs/architecture.md Change Log)
  Geiger  — GPIO24 (pin 18), digital pulse output

Note: this script was described as "delivered" in PI5_SENSOR_SETUP_SESSION.md
from the 2026-07-03 bring-up session, but was never actually committed to the
repo. This is a from-scratch reconstruction matching that session's documented
interface (SPS30 driver, CSV columns, --geiger-pulse-high / -v flags) — treat
it as a first working version, not a byte-for-byte recovery of the original.

Usage:
    python3 sensor_logger.py --csv /home/air/sensor_data/log.csv
    python3 sensor_logger.py --geiger-pulse-high -v
"""

import argparse
import csv
import logging
import logging.handlers
import signal
import sys
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

DEFAULT_CSV = Path.home() / "sensor_data" / "log.csv"
DEFAULT_LOG = Path.home() / "sensor_data" / "sensor_logger.log"
CPM_WINDOW_S = 60  # rolling window for counts-per-minute
READ_INTERVAL_S = 1.0

CSV_COLUMNS = [
    "timestamp_utc",
    "pm1_0_ugm3", "pm2_5_ugm3", "pm4_0_ugm3", "pm10_ugm3",
    "nc0_5", "nc1_0", "nc2_5", "nc4_0", "nc10_0",
    "typical_particle_size_nm",
    "geiger_counts", "geiger_cpm",
]

log = logging.getLogger("sensor_logger")


def setup_logging(log_path: Path, verbose: bool) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if verbose else logging.INFO
    log.setLevel(level)

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    log.addHandler(console)

    file_handler = logging.handlers.RotatingFileHandler(
        log_path, maxBytes=5 * 1024 * 1024, backupCount=5
    )
    file_handler.setFormatter(fmt)
    log.addHandler(file_handler)


class GeigerCounter:
    """Counts pulses on a GPIO pin and reports a rolling counts-per-minute.

    Raspberry Pi 5 note: gpiozero needs the `lgpio` pin factory on the Pi 5
    (the RP1 southbridge chip isn't supported by the old RPi.GPIO backend).
    Install `lgpio` — see requirements.txt. If gpiozero can't find a working
    pin factory it raises at import/construction time, which is exactly the
    kind of thing the diagnostic check (diagnostic.py) should catch before
    flight, not discover mid-flight.
    """

    def __init__(self, pin: int, pulse_high: bool, verbose: bool):
        from gpiozero import Button  # imported here so --help works without hardware

        self._lock = Lock()
        self._timestamps: deque = deque()
        self._total = 0
        self._verbose = verbose

        # pulse_high=True: sensor pulls the pin HIGH on a detection.
        # gpiozero's Button treats "pressed" as the pin going to its active
        # state; pull_up=False + active_state control which edge counts.
        self._button = Button(pin, pull_up=not pulse_high)
        self._button.when_pressed = self._on_pulse

    def _on_pulse(self) -> None:
        now = time.monotonic()
        with self._lock:
            self._timestamps.append(now)
            self._total += 1
        if self._verbose:
            log.debug("Geiger pulse #%d", self._total)

    def snapshot(self) -> tuple[int, float]:
        """Returns (total_counts_since_start, rolling_cpm)."""
        now = time.monotonic()
        with self._lock:
            while self._timestamps and now - self._timestamps[0] > CPM_WINDOW_S:
                self._timestamps.popleft()
            window_count = len(self._timestamps)
            total = self._total
        elapsed = min(now, CPM_WINDOW_S)
        cpm = window_count * (60.0 / CPM_WINDOW_S) if elapsed > 0 else 0.0
        return total, cpm


def read_sps30():
    """Reads one measurement from the SPS30 over I2C.

    Uses Sensirion's official sensirion-i2c-sps30 driver, per
    PI5_SENSOR_SETUP_SESSION.md. Returns a dict of the fields we log, or
    None on read failure (logged, not raised — one bad read shouldn't kill
    the logger).
    """
    try:
        from sensirion_i2c_driver import I2cConnection, LinuxI2cTransceiver
        from sensirion_i2c_sps30.i2c import Sps30I2cDevice
    except ImportError:
        log.error(
            "sensirion-i2c-sps30 / sensirion-i2c-driver not installed — "
            "see payload/sensors/requirements.txt"
        )
        return None

    try:
        with LinuxI2cTransceiver("/dev/i2c-1") as transceiver:
            device = Sps30I2cDevice(I2cConnection(transceiver))
            values = device.read_measured_values()
            return {
                "pm1_0_ugm3": values.mass_concentration_pm1p0.value,
                "pm2_5_ugm3": values.mass_concentration_pm2p5.value,
                "pm4_0_ugm3": values.mass_concentration_pm4p0.value,
                "pm10_ugm3": values.mass_concentration_pm10p0.value,
                "nc0_5": values.number_concentration_pm0p5.value,
                "nc1_0": values.number_concentration_pm1p0.value,
                "nc2_5": values.number_concentration_pm2p5.value,
                "nc4_0": values.number_concentration_pm4p0.value,
                "nc10_0": values.number_concentration_pm10p0.value,
                "typical_particle_size_nm": values.typical_particle_size.value,
            }
    except Exception as exc:  # noqa: BLE001 — log and continue, don't crash the logger
        log.warning("SPS30 read failed: %s", exc)
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="AirTUM sensor logger (SPS30 + Geiger)")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Output CSV path")
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG, help="Log file path")
    parser.add_argument("--geiger-pin", type=int, default=24, help="Geiger GPIO pin (BCM numbering)")
    parser.add_argument(
        "--geiger-pulse-high", action="store_true",
        help="Set if the Geiger module pulls the pin HIGH on a detection (default: LOW pulse)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="DEBUG logging, logs every pulse")
    args = parser.parse_args()

    setup_logging(args.log_file, args.verbose)
    log.info("AirTUM sensor logger starting — csv=%s", args.csv)

    args.csv.parent.mkdir(parents=True, exist_ok=True)
    write_header = not args.csv.exists()

    try:
        geiger = GeigerCounter(args.geiger_pin, args.geiger_pulse_high, args.verbose)
    except Exception as exc:  # noqa: BLE001
        log.error("Geiger counter init failed on GPIO%d: %s", args.geiger_pin, exc)
        log.error("On a Pi 5, make sure `lgpio` is installed — see requirements.txt")
        return 1

    running = True

    def _stop(_signum, _frame):
        nonlocal running
        log.info("Shutdown signal received, stopping after current read")
        running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    with open(args.csv, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if write_header:
            writer.writeheader()
            f.flush()

        row_count = 0
        error_count = 0

        while running:
            loop_start = time.monotonic()
            timestamp = datetime.now(timezone.utc).isoformat()

            sps = read_sps30()
            total, cpm = geiger.snapshot()

            row = {"timestamp_utc": timestamp, "geiger_counts": total, "geiger_cpm": round(cpm, 2)}
            if sps is not None:
                row.update({k: round(v, 3) if isinstance(v, float) else v for k, v in sps.items()})
            else:
                error_count += 1
                for col in CSV_COLUMNS:
                    row.setdefault(col, "")

            writer.writerow(row)
            f.flush()
            row_count += 1

            if sps is not None:
                log.info(
                    "PM1.0=%.1f PM2.5=%.1f PM10=%.1f ug/m3 | Geiger CPM=%.1f (total=%d)",
                    row.get("pm1_0_ugm3", 0), row.get("pm2_5_ugm3", 0),
                    row.get("pm10_ugm3", 0), cpm, total,
                )

            if row_count % 60 == 0:
                log.info("Rows written: %d, SPS30 read errors: %d", row_count, error_count)

            elapsed = time.monotonic() - loop_start
            time.sleep(max(0.0, READ_INTERVAL_S - elapsed))

    log.info("Stopped. Rows written: %d", row_count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
