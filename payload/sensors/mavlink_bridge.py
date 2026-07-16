#!/usr/bin/env python3
"""
AirTUM — MAVLink Bridge (Raspberry Pi 5 → Flight Controller)

Replaces the MAVLink job of the retired XIAO ESP32-S3 firmware
(payload/firmware/src/main.cpp): reads the latest sensor values and injects
them into the ArduPlane flight controller as NAMED_VALUE_FLOAT messages at
1 Hz, over the Pi's UART (GPIO14/15 → FC USART1 pads T1/R1, SERIAL1_PROTOCOL=2
— as-built wiring 2026-07-16, see the param file Change Log).

From the FC onward the data flows automatically: into the .bin SD log (NVAL
messages, consumed post-flight by payload/scripts/parse_log.py) and — since
the ELRS MAVLink mode decision (2026-07-09) — live down the shared 2.4 GHz
RC/telemetry link to the ground laptop (see ground_station/README.md).

What it sends:
  - One NAMED_VALUE_FLOAT per channel, 1 Hz:
      PM1_0, PM2_5, PM4_0, PM10, CO2_PPM, TEMP_C, RH_PCT, PRESSURE,
      VOC_IDX, NOX_IDX          (same names as the old ESP32 firmware,
                                 so parse_log.py needs no changes)
      GEIGER_CPM                (new — the ESP32 firmware never had the
                                 Geiger counter; ⚠️ raw CPM, not yet
                                 dose-calibrated, tube model unconfirmed)
  - A 1 Hz HEARTBEAT (MAV_TYPE_ONBOARD_CONTROLLER) so FC/GCS see the Pi
    as a live component.
  - The boot diagnostic verdict (diagnostic.py's JSON status file) as
    STATUSTEXT messages, once on startup — this is what finally gets the
    pre-flight sensor check onto the ground laptop before arming (closes
    the "pre-flight gate to ground" open issue from
    PI5_SENSOR_SETUP_SESSION.md).

Sensor sourcing: values are read from sensor_logger.py's CSV (tail of the
file) rather than opening the I2C bus a second time — two processes reading
the SPS30 concurrently would fight over the bus. sensor_logger.py stays the
single owner of the hardware; this bridge is a pure consumer. Channels whose
sensors aren't wired yet (SCD41/BME680/SGP41 — still to order) are simply
not sent until their columns appear in the CSV.

Usage:
    python3 mavlink_bridge.py                       # defaults
    python3 mavlink_bridge.py --port /dev/serial0 --baud 115200 -v
    python3 mavlink_bridge.py --csv /home/air/sensor_data/log.csv

Baud note: default 460800 (team decision 2026-07-16) matches
SERIAL1_BAUD,460 in firmware/ardupilot_params/airtum_lark_v1.param — the
FC side MUST be set to the same rate or nothing flows. (Not to be confused
with the ELRS RX on SERIAL3, which is independently fixed at 460800.)
"""

import argparse
import csv
import json
import logging
import logging.handlers
import signal
import sys
import time
from pathlib import Path

DEFAULT_CSV = Path.home() / "sensor_data" / "log.csv"
DEFAULT_DIAG = Path.home() / "sensor_data" / "diagnostic.json"
DEFAULT_LOG = Path.home() / "sensor_data" / "mavlink_bridge.log"
DEFAULT_PORT = "/dev/serial0"
DEFAULT_BAUD = 460800  # must match SERIAL2_BAUD,460 on the FC (2026-07-16)
SEND_INTERVAL_S = 1.0

# CSV column (sensor_logger.py schema) → MAVLink NAMED_VALUE_FLOAT name.
# NAMED_VALUE_FLOAT names are limited to 10 characters by the MAVLink spec —
# every name below fits, do not extend past 10 chars.
CSV_TO_MAVLINK = {
    "pm1_0_ugm3": "PM1_0",
    "pm2_5_ugm3": "PM2_5",
    "pm4_0_ugm3": "PM4_0",
    "pm10_ugm3": "PM10",
    "co2_ppm": "CO2_PPM",        # SCD41 — column appears once wired in
    "temp_c": "TEMP_C",          # BME680 (wired 2026-07-16; SCD41 later)
    "rh_pct": "RH_PCT",          # BME680
    "pressure_hpa": "PRESSURE",  # BME680
    "gas_res_ohm": "GAS_OHM",    # BME680 raw gas resistance (no BSEC yet)
    "voc_idx": "VOC_IDX",        # needs Bosch BSEC or SGP41 — not logged yet
    "nox_idx": "NOX_IDX",        # SGP41
    "geiger_cpm": "GEIGER_CPM",
}

log = logging.getLogger("mavlink_bridge")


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


def read_latest_csv_row(csv_path: Path) -> dict | None:
    """Returns the last data row of sensor_logger.py's CSV as a dict, or None.

    Reads only the tail of the file (last ~8 KB) so this stays O(1) as the
    log grows over a 20-minute flight.
    """
    try:
        with open(csv_path, "r", newline="") as f:
            header = f.readline().strip()
            if not header:
                return None
            f.seek(0, 2)  # end
            f.seek(max(0, f.tell() - 8192))
            tail = f.read().strip().splitlines()
    except OSError as exc:
        log.debug("CSV not readable yet: %s", exc)
        return None

    columns = header.split(",")
    for line in reversed(tail):
        if line == header or not line.strip():
            continue
        values = next(csv.reader([line]))
        if len(values) == len(columns):
            return dict(zip(columns, values))
    return None


def connect_mavlink(port: str, baud: int, sysid: int):
    """Opens the serial MAVLink connection to the FC (lazy import so --help
    works without pymavlink installed)."""
    from pymavlink import mavutil

    conn = mavutil.mavlink_connection(
        port,
        baud=baud,
        source_system=sysid,
        source_component=mavutil.mavlink.MAV_COMP_ID_ONBOARD_COMPUTER,
    )
    return conn


def send_heartbeat(conn) -> None:
    from pymavlink import mavutil

    conn.mav.heartbeat_send(
        mavutil.mavlink.MAV_TYPE_ONBOARD_CONTROLLER,
        mavutil.mavlink.MAV_AUTOPILOT_INVALID,
        0, 0, mavutil.mavlink.MAV_STATE_ACTIVE,
    )


def send_named_float(conn, name: str, value: float, boot_ms: int) -> None:
    conn.mav.named_value_float_send(boot_ms, name.encode("ascii"), value)


def send_statustext(conn, text: str, severity: int) -> None:
    """STATUSTEXT is capped at 50 chars per message — chunk longer text."""
    for i in range(0, len(text), 50):
        conn.mav.statustext_send(severity, text[i:i + 50].encode("ascii"))


def send_diagnostic_status(conn, diag_path: Path) -> None:
    """Forwards diagnostic.py's verdict to the GCS as STATUSTEXT.

    Shows up in Mission Planner's message panel before arming — the ground
    crew sees PASS/FAIL per sensor without an SSH session to the Pi.
    """
    from pymavlink import mavutil

    if not diag_path.exists():
        send_statustext(
            conn, "AirTUM diag: no status file - run diagnostic.py",
            mavutil.mavlink.MAV_SEVERITY_WARNING,
        )
        log.warning("Diagnostic status file missing: %s", diag_path)
        return

    try:
        status = json.loads(diag_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        send_statustext(
            conn, "AirTUM diag: status file unreadable",
            mavutil.mavlink.MAV_SEVERITY_WARNING,
        )
        log.warning("Diagnostic status file unreadable: %s", exc)
        return

    all_ok = bool(status.get("all_ok"))
    severity = (
        mavutil.mavlink.MAV_SEVERITY_INFO if all_ok
        else mavutil.mavlink.MAV_SEVERITY_CRITICAL
    )
    send_statustext(
        conn, f"AirTUM diag: {'PASS' if all_ok else 'FAIL - do not fly'}", severity
    )
    for name, result in status.get("results", {}).items():
        ok = result.get("detected", result.get("gpio_claimable", False))
        if not ok:
            send_statustext(
                conn, f"AirTUM diag: {name} FAIL",
                mavutil.mavlink.MAV_SEVERITY_CRITICAL,
            )
    log.info("Diagnostic verdict sent to GCS: all_ok=%s", all_ok)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AirTUM MAVLink bridge (Pi 5 sensor data → FC UART2)"
    )
    parser.add_argument("--port", default=DEFAULT_PORT, help="Serial port to the FC")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD,
                        help="Baud rate (default 460800 = SERIAL2_BAUD,460 on the FC)")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV,
                        help="sensor_logger.py CSV to read values from")
    parser.add_argument("--diag-file", type=Path, default=DEFAULT_DIAG,
                        help="diagnostic.py status JSON to forward as STATUSTEXT")
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--sysid", type=int, default=1,
                        help="MAVLink system ID (must match the FC's SYSID_THISMAV, default 1)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    setup_logging(args.log_file, args.verbose)
    log.info("AirTUM MAVLink bridge starting — port=%s baud=%d csv=%s",
             args.port, args.baud, args.csv)

    try:
        conn = connect_mavlink(args.port, args.baud, args.sysid)
    except Exception as exc:  # noqa: BLE001
        log.error("Could not open %s: %s", args.port, exc)
        log.error("Check enable_uart=1 in /boot/firmware/config.txt and that the "
                  "serial console is disabled (raspi-config → Interface → Serial).")
        return 1

    running = True

    def _stop(_signum, _frame):
        nonlocal running
        log.info("Shutdown signal received")
        running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    start = time.monotonic()
    send_diagnostic_status(conn, args.diag_file)

    sent_total = 0
    stale_warned = False

    while running:
        loop_start = time.monotonic()
        boot_ms = int((loop_start - start) * 1000)

        send_heartbeat(conn)

        row = read_latest_csv_row(args.csv)
        if row is None:
            if not stale_warned:
                log.warning("No sensor CSV data yet at %s — sending heartbeat only", args.csv)
                stale_warned = True
        else:
            stale_warned = False
            for col, mav_name in CSV_TO_MAVLINK.items():
                raw = row.get(col, "")
                if raw in ("", None):
                    continue  # sensor not wired / bad read this second
                try:
                    send_named_float(conn, mav_name, float(raw), boot_ms)
                    sent_total += 1
                except ValueError:
                    log.debug("Non-numeric value for %s: %r", col, raw)

            if sent_total and sent_total % 300 == 0:
                log.info("NAMED_VALUE_FLOAT messages sent: %d", sent_total)

        elapsed = time.monotonic() - loop_start
        time.sleep(max(0.0, SEND_INTERVAL_S - elapsed))

    log.info("Stopped. Messages sent: %d", sent_total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
