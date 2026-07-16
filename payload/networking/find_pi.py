#!/usr/bin/env python3
"""
AirTUM — laptop-side listener for the Pi's discovery beacon.

Run on any laptop on the same network as the Pi (hotspot or direct
ethernet cable):

    python3 find_pi.py

Prints the Pi's hostname and IP(s) every time a beacon arrives (every ~5 s).
Then: ssh air@<ip>   (or ssh air@airtum-pi.local if mDNS works for you).

Windows note: allow python through the firewall prompt on first run.
"""

import json
import socket

PORT = 5005

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("", PORT))
print(f"Listening for AirTUM Pi beacons on UDP :{PORT} ... (Ctrl+C to stop)")

while True:
    data, (addr, _) = sock.recvfrom(4096)
    try:
        info = json.loads(data)
    except json.JSONDecodeError:
        continue
    if "airtum_pi" in info:
        print(f"Pi '{info['airtum_pi']}' at {addr} — all IPs: "
              f"{', '.join(info.get('ips', []) or ['?'])} "
              f"(beacon uptime {info.get('uptime_s', '?')} s)")
