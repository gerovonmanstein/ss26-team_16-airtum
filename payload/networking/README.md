# AirTUM — Pi 5 Field Network Access

Goal: from power-on, the Pi automatically gets itself reachable with **zero interaction**, via three redundant paths, so anyone on the team can SSH in at the field or on the bench.

> **Decision update (2026-07-16):** the team's PRIMARY ground-access path is now the **direct ethernet cable** — deterministic, no radio dependencies, right for pre-flight troubleshooting. Hotspot autoconnect remains available as an optional extra (run the script with SSID/password if wanted), but is no longer required. Install with `sudo bash setup_pi_network.sh --no-wifi`.

The paths (all can be active simultaneously, first available wins):

1. **Direct ethernet cable (primary)** — plug a plain ethernet cable between the Pi and a laptop; both sides self-assign link-local addresses (169.254.x.x) and `ssh air@airtum-pi.local` just works. No router, no configuration, works when all radios are down.
2. **Phone hotspot (optional)** — NetworkManager background-scans forever and joins any configured team hotspot within seconds of it appearing. Multiple team members' hotspots can be stored (priority-ordered).
3. **Discovery beacon** — the Pi broadcasts its hostname + IPs via UDP :5005 every 5 s on every connected network, so a laptop can find it even when mDNS is blocked (some hotspots / Windows setups).

---

## One-time setup (on the Pi)

```bash
cd ~/airtum/payload/networking

# add each team member's hotspot (re-run per hotspot; higher priority wins)
sudo bash setup_pi_network.sh "AlicePhone" "password1" 20
sudo bash setup_pi_network.sh "BobPhone"   "password2" 10

# or, to only install the ethernet/ssh/beacon parts:
sudo bash setup_pi_network.sh --no-wifi
```

The script is idempotent — re-running updates rather than duplicates. It also disables WiFi powersave (hotspot SSH drops without this), enables SSH + avahi on boot, and installs `network-beacon.service`.

⚠️ **Never commit hotspot SSIDs/passwords to this repo — it is public** (see `docs/raspberry_pi_5.md`). The credentials live only on the Pi's SD card, passed as script arguments.

## Connecting from a laptop

| Situation | Do this |
|---|---|
| Hotspot up | Join the same hotspot → `ssh air@airtum-pi.local` |
| mDNS not resolving | `python3 find_pi.py` → shows the Pi's IP → `ssh air@<ip>` |
| No hotspot at all | Ethernet cable Pi↔laptop, wait ~30 s → `ssh air@airtum-pi.local` |
| Windows + cable + no mDNS | `find_pi.py` also works over the cable (link-local broadcast) |

Notes:
- iPhone hotspots: enable **"Maximize Compatibility"**, and keep the hotspot screen open while the Pi connects the first time.
- Prefer a **5 GHz** hotspot when the phone supports it — keeps the hotspot off the ELRS 2.4 GHz band.
- Hotspot must be **broadcasting before/while the Pi boots or within scan range at any time after** — NetworkManager retries indefinitely (`autoconnect-retries 0`), so bringing the hotspot up minutes after boot is fine.

## Files

- `setup_pi_network.sh` — one-shot installer (nmcli profiles, powersave off, ssh/avahi, beacon service)
- `beacon.py` — Pi-side UDP broadcast beacon (stdlib only)
- `find_pi.py` — laptop-side listener
- `network-beacon.service` — systemd unit template (path substituted by the installer)

## Change Log

- **2026-07-16** — Created. Closes the "add other team members' hotspots + decide access redundancy" future task in `docs/raspberry_pi_5.md` (that doc now points here).
