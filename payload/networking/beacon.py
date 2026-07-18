#!/usr/bin/env python3
"""
AirTUM — Pi discovery beacon.

Broadcasts a small JSON packet (hostname + all IPs + uptime) via UDP to
255.255.255.255:5005 every 5 seconds, on every network the Pi is connected
to. Lets a laptop find the Pi's IP address even when mDNS
(`airtum-pi.local`) is blocked by the hotspot or by Windows.

Laptop side: `python3 find_pi.py` (same folder) — prints every beacon heard.

Runs as a systemd service (network-beacon.service, installed by
setup_pi_network.sh). Zero dependencies beyond the standard library.
"""

import json
import socket
import subprocess
import time

PORT = 5005
INTERVAL_S = 5.0


def get_ips() -> list[str]:
    """All non-loopback IPv4 addresses, via `hostname -I` (simplest reliable
    source on Pi OS; no third-party deps)."""
    try:
        out = subprocess.run(["hostname", "-I"], capture_output=True,
                             text=True, timeout=5).stdout
        return [ip for ip in out.split() if "." in ip]
    except (subprocess.SubprocessError, OSError):
        return []


def main() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    start = time.monotonic()
    hostname = socket.gethostname()

    while True:
        payload = json.dumps({
            "airtum_pi": hostname,
            "ips": get_ips(),
            "uptime_s": int(time.monotonic() - start),
        }).encode()
        try:
            sock.sendto(payload, ("255.255.255.255", PORT))
        except OSError:
            pass  # no network yet — keep trying, that's the whole point
        time.sleep(INTERVAL_S)


if __name__ == "__main__":
    main()
