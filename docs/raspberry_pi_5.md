# AirTUM — Raspberry Pi 5 Companion Computer

Goal: Document how to reach the team's Raspberry Pi 5 over SSH, why it only joins personal mobile hotspots and not eduroam, and what's still needed so the rest of the team can connect to it independently.

Hardware:
	- Raspberry Pi 5 (gifted by TUM) — companion computer, replaces the XIAO ESP32-S3 (see `docs/architecture.md`)
	- OS: Raspberry Pi OS Lite (64-bit), headless, cloud-init based (`user-data`/`meta-data`/`network-config` on the boot partition)

---

Key Architectural Decisions:

1. Network — Personal Mobile Hotspot Only, Not Eduroam
	- eduroam is WPA2-Enterprise, which Raspberry Pi Imager's headless wifi field does not support directly
	- Many eduroam deployments enable client isolation, which blocks the laptop and Pi from reaching each other over SSH even if the Pi could join in the first place
	- A personal mobile hotspot avoids both problems and is exactly what Imager's headless config is built for
	- Consequence: the Pi currently only has network credentials for one team member's hotspot. If that person is unavailable, nobody else can reach the Pi — see Future Tasks below

2. SSH Access
	- Host: `airtum-pi.local` (mDNS hostname — resolves automatically once you're on the same network as the Pi)
	- Username: `air`
	- Password: **not listed in this document, intentionally.** This repository is public (see `.github/FUNDING.yml`, MIT/CC BY-SA license in `README.md`) — committing a plaintext password here would expose it permanently, even if the line is deleted later, because it stays in git history forever. Get the current password from the team directly (in person / private channel) until a proper shared-secrets location is agreed — see Future Tasks
	- Connect: `ssh air@airtum-pi.local` (once your device is on the same hotspot the Pi is configured for)

3. Flashing / Recovery Procedure (if the Pi needs to be re-imaged)
	- Use Raspberry Pi Imager → OS: Raspberry Pi OS Lite (64-bit)
	- In Advanced Options (gear icon / Ctrl+Shift+X): set hostname (`airtum-pi`), username/password, enable SSH, and configure wifi — hostname/username/SSH and wifi are on separate tabs, easy to configure one and miss the other
	- Wifi SSID and password are case-sensitive — verify exact capitalization before flashing
	- The hotspot must be broadcasting *before* first boot, or the Pi never picks up the wifi credentials
	- After flashing, the boot partition's `user-data`/`meta-data`/`network-config` files can be checked directly to confirm hostname, user, SSH, and wifi settings before the final boot

---

4. Boot-Time Auto-Connect, Multiple Hotspots, Wired Fallback (2026-07-16)
	- Implemented in [`payload/networking/`](../payload/networking/README.md): `setup_pi_network.sh` adds any number of team hotspots as NetworkManager profiles with `autoconnect-retries 0` — the Pi background-scans indefinitely and joins whichever configured hotspot appears, whenever it appears (before or after boot)
	- Wired fallback: `eth-direct` link-local profile — a plain ethernet cable Pi↔laptop gives `ssh air@airtum-pi.local` with no router
	- Discovery beacon: `network-beacon.service` broadcasts hostname+IPs on UDP :5005 every 5 s; laptop-side `find_pi.py` prints the Pi's IP when mDNS fails
	- This resolves the first Future Task below (hotspot redundancy); credentials still live only on the Pi, never in the repo

---

Flagged, Not Yet Actioned:

Future Tasks (TO BE DISCUSSED):
	- ~~Add the other team members' mobile hotspot SSIDs to the Pi's `network-config` so anyone can connect~~ — resolved 2026-07-16, see decision 4 / `payload/networking/`
	- Decide where hotspot names/passwords and the Pi's SSH password actually live long-term. **Do not commit them to this repository — it is public.** Options: a shared password manager (team vault), a `.env`/secrets file added to `.gitignore` and shared out-of-band, or a private team channel
	- Once a storage location is agreed, this document should only ever reference *where* to find credentials, never the credentials themselves — update this section accordingly

---

Reference links
	- Raspberry Pi 5 product page (https://www.raspberrypi.com/products/raspberry-pi-5/)
	- Raspberry Pi Imager (https://www.raspberrypi.com/software/)
	- [`PI5_SENSOR_SETUP_SESSION.md`](../PI5_SENSOR_SETUP_SESSION.md) — sensor wiring and firmware session notes
	- [`docs/architecture.md`](architecture.md) — full system architecture, Pi 5 weight budget flag

---

## Change Log

- **2026-07-16** — Added decision 4 (boot-time network auto-connect): multiple-hotspot autoconnect with infinite retry, ethernet link-local fallback, and a UDP discovery beacon — implemented in `payload/networking/`. First Future Task (hotspot redundancy) resolved; credential-storage question remains open.
- **2026-07-04** — Created. Splits SSH/network content out of `PI5_SENSOR_SETUP_SESSION.md` into its own reference doc, written in the same style as `docs/drone-telemetry-&-drone-to-ground-comms.md`. Password and future hotspot credentials are deliberately not included — this repo is public, so committing them would expose them permanently in git history. See the security note in section 2 above.
