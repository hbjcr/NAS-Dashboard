#!/bin/bash
# Uninstalls the dashboard feeder from Unraid: stops it, removes it from /boot/config/go, deletes
# /boot/config/nasdash (program and config.json) and its log, then asks whether to remove the Python plugin.
#   bash /boot/config/nasdash/uninstall-unraid.sh          (add --yes to remove everything without asking)
HERE="$(cd "$(dirname "$0")" && pwd)"
exec bash "$HERE/setup-unraid.sh" uninstall "$@"
