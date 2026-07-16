#!/usr/bin/env bash
# AirTUM — Pi 5 network auto-connect setup (run ON the Pi, once per hotspot)
#
# What it does:
#   1. Adds a WiFi profile for a phone hotspot with autoconnect + infinite
#      retries — NetworkManager then keeps scanning in the background forever
#      and joins the hotspot within ~seconds of it appearing. Run the script
#      again with another SSID to add more team members' hotspots.
#   2. Disables WiFi powersave (hotspot links drop without this).
#   3. Adds an Ethernet "direct cable" profile (link-local) so
#      `ssh air@airtum-pi.local` works over a plain ethernet cable to a
#      laptop, no router needed — the wired fallback when no hotspot is up.
#   4. Ensures SSH + avahi (mDNS, resolves airtum-pi.local) start on boot.
#   5. Installs the UDP discovery beacon (see beacon.py) so a laptop can
#      find the Pi's IP even when mDNS is blocked.
#
# Usage (on the Pi):
#   sudo bash setup_pi_network.sh "<HotspotSSID>" "<HotspotPassword>" [priority]
#   sudo bash setup_pi_network.sh --no-wifi          # just eth/ssh/beacon parts
#
# Higher priority wins when several known hotspots are visible (default 10).
# NOTE: SSID and password are CASE-SENSITIVE. iPhone users: enable
# "Maximize Compatibility" (forces 2.4 GHz) or the Pi may not see the AP;
# prefer a 5 GHz-capable hotspot when possible so it doesn't share the band
# with the ELRS 2.4 GHz link.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Run with sudo." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# --- 1. Hotspot WiFi profile -------------------------------------------------
if [[ "${1:-}" != "--no-wifi" ]]; then
    SSID="${1:?Usage: sudo bash setup_pi_network.sh \"<SSID>\" \"<password>\" [priority]}"
    PSK="${2:?Missing hotspot password}"
    PRIORITY="${3:-10}"
    CON_NAME="hotspot-${SSID// /_}"

    if nmcli -t -f NAME connection show | grep -Fxq "$CON_NAME"; then
        echo "Profile $CON_NAME exists — updating password/priority"
        nmcli connection modify "$CON_NAME" \
            wifi-sec.psk "$PSK" \
            connection.autoconnect yes \
            connection.autoconnect-priority "$PRIORITY" \
            connection.autoconnect-retries 0
    else
        nmcli connection add type wifi ifname wlan0 con-name "$CON_NAME" ssid "$SSID" \
            wifi-sec.key-mgmt wpa-psk \
            wifi-sec.psk "$PSK" \
            connection.autoconnect yes \
            connection.autoconnect-priority "$PRIORITY" \
            connection.autoconnect-retries 0
        echo "Added hotspot profile: $CON_NAME (priority $PRIORITY)"
    fi
fi

# --- 2. WiFi powersave off ---------------------------------------------------
cat > /etc/NetworkManager/conf.d/wifi-powersave-off.conf << 'EOF'
# AirTUM: keep WiFi awake — powersave makes hotspot SSH sessions drop
[connection]
wifi.powersave = 2
EOF

# --- 3. Ethernet direct-cable fallback ---------------------------------------
if ! nmcli -t -f NAME connection show | grep -Fxq "eth-direct"; then
    nmcli connection add type ethernet ifname eth0 con-name eth-direct \
        ipv4.method link-local ipv6.method link-local \
        connection.autoconnect yes \
        connection.autoconnect-priority 5
    echo "Added eth-direct profile (link-local; ssh air@airtum-pi.local over a plain cable)"
fi

# --- 4. SSH + mDNS on boot ---------------------------------------------------
systemctl enable --now ssh avahi-daemon

# --- 5. Discovery beacon -----------------------------------------------------
if [[ -f "$SCRIPT_DIR/network-beacon.service" ]]; then
    sed "s|__SCRIPT_DIR__|$SCRIPT_DIR|" "$SCRIPT_DIR/network-beacon.service" \
        > /etc/systemd/system/network-beacon.service
    systemctl daemon-reload
    systemctl enable --now network-beacon.service
    echo "Beacon installed (UDP broadcast :5005 — listen with find_pi.py on the laptop)"
fi

nmcli radio wifi on
systemctl restart NetworkManager

echo
echo "Done. Known connections:"
nmcli -f NAME,TYPE,AUTOCONNECT,AUTOCONNECT-PRIORITY connection show
echo
echo "NetworkManager now background-scans forever; the Pi joins any of the"
echo "configured hotspots automatically after boot — no interaction needed."
