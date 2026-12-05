#!/bin/bash
# One-step setup on Unraid. In the Unraid terminal (as root):
#
#   curl -sL https://github.com/hbjcr/NAS-Dashboard/archive/refs/heads/main.tar.gz | tar xz -C /tmp
#   bash /tmp/NAS-Dashboard-main/feeder/setup-unraid.sh
#
# It installs Python if needed, copies the feeder to the flash drive (/boot/config/nasdash), detects the
# hardware, writes config.json, adds the feeder to /boot/config/go and starts it. Run it again any time;
# your config.json settings are kept.   Remove it: bash /boot/config/nasdash/uninstall-unraid.sh
HERE="$(cd "$(dirname "$0")" && pwd)"

if ! command -v python3 >/dev/null; then
    echo "== Installing the 'Python 3 for UNRAID' plugin"
    export NASDASH_PLUGIN_INSTALLED=1
    plugin install https://raw.githubusercontent.com/desertwitch/python-unRAID/main/plugin/dwpython.plg || {
        echo "Could not install it: add 'Python 3 for UNRAID' from Community Apps, then run this again."
        exit 1
    }
    hash -r
fi

if [ "$1" = "uninstall" ]; then
    shift
    exec python3 "$HERE/nasdash.py" --uninstall "$@"
fi
exec python3 "$HERE/nasdash.py" --setup
