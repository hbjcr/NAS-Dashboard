#!/bin/bash
# Unraid: starts the dashboard feeder in the background (setup-unraid.sh runs this at every boot).
# Run it by hand to restart the feeder, e.g. after changing config.json.
DIR="$(cd "$(dirname "$0")" && pwd)"
LOG=/var/log/nasdash.log

pkill -f "$DIR/nasdash.py" && sleep 1   # restart cleanly if it's already running

nohup bash -c "
  for i in \$(seq 1 120); do command -v python3 >/dev/null && break; sleep 2; done   # plugins may still be installing
  exec python3 '$DIR/nasdash.py' --config '$DIR/config.json'
" >> "$LOG" 2>&1 &
echo "nasdash started (log: $LOG)"
