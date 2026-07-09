@echo off
REM AirTUM — ground-station telemetry fan-out (Windows; Linux/macOS: start_telemetry.sh)
REM
REM The Boxer's TX Backpack pushes MAVLink as UDP to port 14550, but only ONE
REM process can bind that port. This script runs MAVProxy as a hub that binds
REM 14550 and mirrors the full stream to:
REM   127.0.0.1:14551 = Mission Planner / QGroundControl
REM   127.0.0.1:14552 = live_csv_adapter.py / custom visualization scripts
REM Add more --out lines for more consumers - every consumer sees identical data.
REM
REM Prerequisites: laptop is on the Backpack's WiFi (AP "ExpressLRS TX Backpack
REM XXXXXX", password "expresslrs") or the shared hotspot; pip install -r
REM ground_station\requirements.txt. See ground_station\README.md.
REM Windows firewall: allow Python/MAVProxy to receive UDP when prompted.

where mavproxy.py >nul 2>nul
if errorlevel 1 (
    echo mavproxy.py not found - run: pip install -r %~dp0requirements.txt
    exit /b 1
)

echo AirTUM telemetry fan-out: UDP 14550 (Backpack) -^> 14551 (Mission Planner) + 14552 (visualizers)
echo Connect Mission Planner to UDP port 14551. Ctrl-C stops the fan-out.

mavproxy.py --master=udp:0.0.0.0:14550 --out=udp:127.0.0.1:14551 --out=udp:127.0.0.1:14552 --streamrate=-1
