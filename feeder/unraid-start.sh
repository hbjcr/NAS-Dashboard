#!/bin/bash
# Unraid: starts the dashboard feeder in the background.
# Use it as a User Scripts script with the schedule "At Startup of Array" (and run it by hand after updates).
# Expects the feeder folder at /mnt/user/appdata/nasdash (change DIR if you put it elsewhere).
DIR=/mnt/user/appdata/nasdash
LOG=/var/log/nasdash.log

if ! command -v python3 >/dev/null; then
    echo "python3 not found: install the 'Python 3 for UNRAID' plugin from Community Apps" | tee -a "$LOG"
    exit 1
fi

# Restart cleanly if it's already running (e.g. after copying a new version).
pkill -f "$DIR/nasdash.py" && sleep 1

nohup python3 "$DIR/nasdash.py" >> "$LOG" 2>&1 &
echo "nasdash started (pid $!), log: $LOG"
