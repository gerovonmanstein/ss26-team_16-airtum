#!/usr/bin/env python3
"""
AirTUM — Sensor Logger (Raspberry Pi 5)

Reads the SPS30 (PM, I2C), BME680 (T/RH/P/gas, I2C) and the Geiger counter
(GPIO pulse) and logs everything to one CSV, with console + rotating-file
logging. mavlink_bridge.py tails this CSV and forwards the values to the FC.

Hardware: Raspberry Pi 5
  SPS30   — I2C1 (SDA=GPIO2/pin3, SCL=GPIO3/pin5), address 0x69
            SEL pin GROUNDED (pin 9) — per the Sensirion datasheet SEL->GND
            selects I2C, floating selects UART. (An earlier note here said
            the opposite; the flying wiring grounds SEL and is correct.)
  BME680  — same I2C1 bus, address 0x76 (SDO->GND) or 0x77 (auto-detected)
            VCC->pin 1 (3.3V!), GND->pin 14, SDA->pin 3, SCL->pin 5
  Geiger  — GPIO24 (pin 18), digital pulse output; 3.3V on pin 17, GND pin 20

Design rules:
  - A missing/failed aux sensor must NEVER kill the logger: its columns are
    left empty for that row and the loop keeps running.
  - This process is the single owner of the I2C bus (bridge reads the CSV).
  - CSV columns temp_c / rh_pct / pressure_hpa / gas_res_ohm match
    mavlink_bridge.py's CSV_TO_MAVLINK map, so the bridge needs no changes.
  - VOC *index* needs Bosch's proprietary BSEC library — we log raw gas
    resistance (ohm) instead; voc_idx stays absent until BSEC/SGP41 exists.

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
CPM_WINDOW_S = 60          # rolling window for counts-per-minute
READ_INTERVAL_S = 1.0
SPS30_I2C_PORT = "/dev/i2c-1"
SPS30_MAX_CONSECUTIVE_ERRORS = 5   # reconnect after this many failed reads

CSV_COLUMNS = [
    "timestamp_utc",
    # SPS30
    "pm1_0_ugm3", "pm2_5_ugm3", "pm4_0_ugm3", "pm10_ugm3",
    "nc0_5", "nc1_0", "nc2_5", "nc4_0", "nc10_0",
    "typical_particle_size_nm",
    # BME680 (names match mavlink_bridge.CSV_TO_MAVLINK)
    "temp_c", "rh_pct", "pressure_hpa", "gas_res_ohm",
    # Geiger
    "geiger_counts", "geiger_cpm",
]

log = logging.getLogger("sensor_logger")


def setup_logging(log_path: Path, verbose: bool) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log.setLevel(logging.DEBUG if verbose else logging.INFO)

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
    """Counts pulses on a GPIO pin, reports a rolling counts-per-minute.

    Pi 5: gpiozero needs the `lgpio` pin factory (RP1 southbridge — the old
    RPi.GPIO backend does not work). See requirements.txt.
    """

    def __init__(self, pin: int, pulse_high: bool, verbose: bool):
        from gpiozero import Button  # here so --help works without hardware

        self._lock = Lock()
        self._timestamps: deque = deque()
        self._total = 0
        self._verbose = verbose

        self._button = Button(pin, pull_up=not pulse_high, bounce_time=0.0002)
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
        cpm = window_count * (60.0 / CPM_WINDOW_S)
        return total, cpm


class Sps30Reader:
    """Persistent SPS30 connection: open the bus once, start measurement once
    (required before reads), read every interval, auto-reconnect on repeated
    failures. This mirrors the proven 2026-07-03 bring-up approach instead of
    reopening the bus per read."""

    def __init__(self, i2c_port: str = SPS30_I2C_PORT):
        self._port = i2c_port
        self._transceiver = None
        self._sensor = None
        self._consecutive_errors = 0
        self.available = False
        self._connect()

    def _connect(self) -> None:
        from sensirion_i2c_driver import (
            CrcCalculator, I2cConnection, LinuxI2cTransceiver,
        )
        from sensirion_driver_adapters.i2c_adapter.i2c_channel import I2cChannel
        from sensirion_i2c_sps30.device import Sps30Device
        from sensirion_i2c_sps30.commands import OutputFormat

        self.close()
        try:
            self._transceiver = LinuxI2cTransceiver(self._port)
            self._transceiver.__enter__()
            channel = I2cChannel(
                I2cConnection(self._transceiver),
                slave_address=0x69,
                crc=CrcCalculator(8, 0x31, 0xFF, 0x0),
            )
            sensor = Sps30Device(channel)
            try:
                sensor.stop_measurement()  # clear any prior state
            except BaseException:
                pass
            serial_number = sensor.read_serial_number()
            sensor.start_measurement(OutputFormat(1280))  # uint16 format
            self._sensor = sensor
            self._consecutive_errors = 0
            self.available = True
            log.info("SPS30 found (serial=%s) — measurement started, "
                     "readings stabilize in ~8-30 s", serial_number)
        except BaseException as exc:  # noqa: BLE001
            self.close()
            self.available = False
            log.warning("SPS30 not available: %s — PM columns will be empty", exc)

    def read(self) -> dict | None:
        """One measurement as a dict of CSV fields, or None on failure."""
        if not self.available:
            return None
        try:
            (mc_1p0, mc_2p5, mc_4p0, mc_10p0,
             nc_0p5, nc_1p0, nc_2p5, nc_4p0, nc_10p0,
             tps) = self._sensor.read_measurement_values_uint16()
            self._consecutive_errors = 0
            return {
                "pm1_0_ugm3": mc_1p0, "pm2_5_ugm3": mc_2p5,
                "pm4_0_ugm3": mc_4p0, "pm10_ugm3": mc_10p0,
                "nc0_5": nc_0p5, "nc1_0": nc_1p0, "nc2_5": nc_2p5,
                "nc4_0": nc_4p0, "nc10_0": nc_10p0,
                "typical_particle_size_nm": tps,
            }
        except BaseException as exc:  # noqa: BLE001
            self._consecutive_errors += 1
            log.warning("SPS30 read failed (%d consecutive): %s",
                        self._consecutive_errors, exc)
            if self._consecutive_errors >= SPS30_MAX_CONSECUTIVE_ERRORS:
                log.warning("SPS30: %d consecutive failures — reconnecting",
                            self._consecutive_errors)
                self._connect()
            return None

    def close(self) -> None:
        if self._sensor is not None:
            try:
                self._sensor.stop_measurement()
            except BaseException:
                pass
            self._sensor = None
        if self._transceiver is not None:
            try:
                self._transceiver.__exit__(None, None, None)
            except BaseException:
                pass
            self._transceiver = None


class Bme680Reader:
    """BME680 over the shared I2C1 bus via the Pimoroni `bme680` library.

    Auto-detects the address (0x76 = SDO grounded / most GY boards,
    0x77 = Adafruit default). Gas heater: 320 C / 150 ms, the library's
    recommended profile; gas readings are only logged once `heat_stable`.
    """

    def __init__(self):
        self.available = False
        self._sensor = None
        try:
            import bme680
            from smbus2 import SMBus
        except ImportError:
            log.warning("bme680/smbus2 not installed (pip3 install bme680 "
                        "smbus2) — BME680 columns will be empty")
            return

        for addr in (bme680.I2C_ADDR_PRIMARY, bme680.I2C_ADDR_SECONDARY):
            try:
                self._sensor = bme680.BME680(addr, SMBus(1))
                log.info("BME680 found at 0x%02x", addr)
                break
            except (RuntimeError, OSError) as exc:
                log.debug("No BME680 at 0x%02x: %s", addr, exc)
        else:
            log.warning("BME680 not found at 0x76/0x77 — columns will be "
                        "empty. Check wiring (VCC->pin1 3.3V, GND->pin14, "
                        "SDA->pin3, SCL->pin5) and run `i2cdetect -y 1`")
            return

        s = self._sensor
        s.set_humidity_oversample(bme680.OS_2X)
        s.set_pressure_oversample(bme680.OS_4X)
        s.set_temperature_oversample(bme680.OS_8X)
        s.set_filter(bme680.FILTER_SIZE_3)
        s.set_gas_status(bme680.ENABLE_GAS_MEAS)
        s.set_gas_heater_temperature(320)
        s.set_gas_heater_duration(150)
        s.select_gas_heater_profile(0)
        self.available = True

    def read(self) -> dict | None:
        """Latest T/RH/P (+gas once the heater is stable), or None."""
        if not self.available:
            return None
        try:
            if not self._sensor.get_sensor_data():
                return None
            d = self._sensor.data
            out = {
                "temp_c": round(d.temperature, 2),
                "rh_pct": round(d.humidity, 2),
                "pressure_hpa": round(d.pressure, 2),
            }
            if d.heat_stable:
                out["gas_res_ohm"] = round(d.gas_resistance, 1)
            return out
        except (RuntimeError, OSError) as exc:
            log.warning("BME680 read failed: %s", exc)
            return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AirTUM sensor logger (SPS30 + BME680 + Geiger)")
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
    write_header = not args.csv.exists() or args.csv.stat().st_size == 0

    # The Geiger counter is the only sensor whose init failure is fatal:
    # it failing means GPIO itself is broken (lgpio missing / permission),
    # which the diagnostic should have caught — nothing else will work either.
    try:
        geiger = GeigerCounter(args.geiger_pin, args.geiger_pulse_high, args.verbose)
    except Exception as exc:  # noqa: BLE001
        log.error("Geiger counter init failed on GPIO%d: %s", args.geiger_pin, exc)
        log.error("On a Pi 5, make sure `lgpio` is installed — see requirements.txt")
        return 1

    sps30 = Sps30Reader()
    bme = Bme680Reader()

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
        sps_errors = 0
        bme_errors = 0

        while running:
            loop_start = time.monotonic()

            row = {col: "" for col in CSV_COLUMNS}
            row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()

            sps_values = sps30.read()
            if sps_values is not None:
                row.update(sps_values)
            elif sps30.available:
                sps_errors += 1

            bme_values = bme.read()
            if bme_values is not None:
                row.update(bme_values)
            elif bme.available:
                bme_errors += 1

            total, cpm = geiger.snapshot()
            row["geiger_counts"] = total
            row["geiger_cpm"] = round(cpm, 2)

            writer.writerow(row)
            f.flush()
            row_count += 1

            log.info(
                "PM2.5=%s PM10=%s ug/m3 | T=%s C RH=%s %% P=%s hPa gas=%s ohm "
                "| Geiger CPM=%.1f (total=%d)",
                row["pm2_5_ugm3"], row["pm10_ugm3"], row["temp_c"],
                row["rh_pct"], row["pressure_hpa"], row["gas_res_ohm"],
                cpm, total,
            )

            if row_count % 60 == 0:
                log.info("Rows: %d | SPS30 read errors: %d | BME680 read errors: %d",
                         row_count, sps_errors, bme_errors)

            elapsed = time.monotonic() - loop_start
            time.sleep(max(0.0, READ_INTERVAL_S - elapsed))

    sps30.close()
    log.info("Stopped. Rows written: %d", row_count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
