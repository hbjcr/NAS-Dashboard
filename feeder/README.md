# NAS Dashboard feeder

`nasdash.py` reads live stats and sends them to the 960 × 320 screen over its serial port. It runs on **Unraid** (or other Linux) and **Windows**, picks the right data source by itself, and detects the hardware. No configuration is needed.

## Setup: one step

### Windows

Double-click **`setup-windows.bat`** and allow the administrator prompt. It:

1. Installs the Python packages it needs (`pyserial`, `psutil`) into your Python. Install Python from python.org first, with *Add python.exe to PATH* ticked.
2. Installs the **PawnIO** driver, which LibreHardwareMonitor needs to read CPU and motherboard sensors.
3. Downloads **LibreHardwareMonitor** to `C:\Program Files\LibreHardwareMonitor`, unless it's already there or running. It turns on its local web server (127.0.0.1:8085) and sets it to start minimized at every sign-in, elevated and without a UAC prompt.
4. Finds the screen's COM port. It sends a harmless frame to each USB serial port, and the one that answers is the screen. It also detects your network adapters, drives, temperature sensors and UPS, prints what it found and writes `config.json`.
5. Creates the **NAS Dashboard** sign-in task (no window; log in `nasdash.log`) and starts it.

Run it again any time, e.g. after changing hardware. Settings you put in `config.json` yourself are kept. To remove it, see [Uninstall](#uninstall).

### Unraid

In the Unraid terminal:

```bash
curl -sL https://github.com/hbjcr/NAS-Dashboard/archive/refs/heads/main.tar.gz | tar xz -C /tmp
bash /tmp/NAS-Dashboard-main/feeder/setup-unraid.sh
```

It:

1. Installs the **Python 3 for UNRAID** plugin if `python3` is missing. Nothing else is needed: the feeder uses only Python's standard library on Linux, so there's nothing to reinstall after a reboot.
2. Copies the feeder to the flash drive (`/boot/config/nasdash`), so it survives reboots.
3. Detects the screen's serial port, network interfaces, array disks and pools, `sensors` temperatures, RAPL and the UPS, prints what it found and writes `config.json`.
4. Adds the feeder to `/boot/config/go` so it starts at every boot, and starts it now. The log is `/var/log/nasdash.log`.

Run it again any time; your `config.json` settings are kept. After editing `config.json`, restart with `bash /boot/config/nasdash/unraid-start.sh`. To remove it, see [Uninstall](#uninstall).

## After setup: it's already running

Setup starts the feeder in the background, without a window. There's nothing else to launch: the screen fills in within a few seconds, and the feeder starts again by itself at every Windows sign-in or Unraid boot.

### Windows

| What | How |
|---|---|
| Check it's running | Open `feeder\nasdash.log`: it should show `nasdash started (real Windows data, config.json)` and `connected to COMx at 115200 baud`. Or in Task Scheduler, the **NAS Dashboard** task shows *Running* |
| Stop it | `schtasks /end /tn "NAS Dashboard"` |
| Start it again (background) | `schtasks /run /tn "NAS Dashboard"`, or sign out and back in |
| Watch it in a console window | Stop it first, then run `run-windows.bat` (add `--debug` to see every frame sent and received). Ctrl+C stops it; start the background task again afterwards |
| Apply changes to `config.json` | Stop it, then start it again |

### Unraid

| What | How |
|---|---|
| Check it's running | `pgrep -fa nasdash.py`, and `tail -f /var/log/nasdash.log` to follow the log |
| Stop it | `pkill -f nasdash.py` |
| Start or restart it (background) | `bash /boot/config/nasdash/unraid-start.sh`. Also use this after editing `config.json` |
| Watch it in the console | Stop it first, then `python3 /boot/config/nasdash/nasdash.py --debug`. Ctrl+C stops it; start it in the background again afterwards |

Only one copy can drive the screen at a time: a second one says "already running" and exits. That's why you stop the background copy before running it in a console.

## Uninstall

### Windows

Double-click **`uninstall-windows.bat`** in the `feeder` folder and allow the administrator prompt.

| Step | What happens |
|---|---|
| Dashboard | Stops it, removes the *NAS Dashboard* sign-in task and deletes `nasdash.log` |
| `config.json` | Asks before deleting it. The default keeps it, so a later setup reuses your settings |
| LibreHardwareMonitor | Removes its *NAS Dashboard - LibreHardwareMonitor* sign-in task. Then asks before deleting `C:\Program Files\LibreHardwareMonitor`; the default is yes if setup installed it, no if it was already there |
| PawnIO driver | Asks before removing it; the default is yes only if setup installed it. Other monitoring or fan-control apps (e.g. FanControl) may need it |
| Python | Stays installed. To remove the packages: `py -3 -m pip uninstall pyserial psutil` |

`uninstall-windows.bat --yes` removes everything without asking. Afterwards you can delete the repository folder.

### Unraid

```bash
bash /boot/config/nasdash/uninstall-unraid.sh
```

| Step | What happens |
|---|---|
| Feeder | Stops it and removes its line from `/boot/config/go`, so it no longer starts at boot |
| Files | Deletes `/boot/config/nasdash` (program and `config.json`) and `/var/log/nasdash.log` |
| Python 3 for UNRAID plugin | Asks before removing it; the default is yes only if setup installed it. Other scripts or plugins may use Python |

Add `--yes` to remove everything without asking.

## What it detects

Everything set to `"auto"`, or left out of `config.json`, is detected. Detection keeps running, so a screen plugged in later, or disks that appear once the array starts, are picked up by themselves.

| Setting | Unraid | Windows |
|---|---|---|
| Serial port | the USB serial adapter that answers (CH340, CP210x, FTDI, PL2303 first) | same |
| Network rows (3) | physical interfaces: eth0, eth1, … | real adapters, the one with the default route first, labelled eth0, eth1, wifi. Virtual, VPN, Bluetooth and loopback adapters are skipped |
| Disk bays (8) | data disks, then pools, in Unraid's order (parity has no usage to show) | fixed drives (C:, D:, …) |
| Temperatures (7) | `sensors -j`: CPU package (Intel/AMD), PCH, board (Super I/O or ACPI), NIC, DIMMs; HDD max from Unraid | LibreHardwareMonitor: CPU package, PCH, board, DIMMs; HDD max from the drives |
| CPU watts | RAPL | LibreHardwareMonitor |
| NetBird IP | any address in 100.64.0.0/10 | same |
| UPS | apcupsd (port 3551, else `apcaccess`) | apcupsd for Windows, else a USB UPS that Windows shows as a battery |

Slots without a matching sensor show 0. For example, LSI/Broadcom HBAs and most PC network adapters have no temperature sensor. To point a slot at something else, set it in `config.json`; `config.example.json` lists every setting with its default, and `--list-sources` shows the exact names on your machine.

## Running it by hand

| | Windows | Unraid |
|---|---|---|
| real data, in the console | `run-windows.bat` | `python3 nasdash.py` |
| simulated data (tests the screen) | `demo-windows.bat` | `python3 nasdash.py --demo` |
| what it can see | `run-windows.bat sources` | `python3 nasdash.py --list-sources` |
| serial ports | `run-windows.bat list` | `python3 nasdash.py --list-ports` |

Other options: `--debug` (print every frame sent and every byte received), `--dry-run --once` (print the frames for one update, no screen needed), `--port`, `--baud`, `--page 0|1`, `--log FILE`. On Windows start the script with `py -3`, not plain `py`: plain `py` follows the script's `#!` line and can start a different Python that doesn't have the packages. The `.bat` files take care of this.

## Where each value comes from

| Tile | Unraid | Windows |
|---|---|---|
| Status bar | `/etc/unraid-version`, `/proc/uptime` | Windows version and edition, boot time |
| CPU, cores, clock | `/proc/stat`, `/proc/cpuinfo` | psutil; real clocks from LibreHardwareMonitor (Windows itself only reports the base clock) |
| Disks | `disks.ini`: usage, health, temperature, spin state | psutil usage; temperature from LibreHardwareMonitor if set per bay; health always green |
| Memory | `/proc/meminfo`, ZFS ARC | psutil: in use, standby cache, free (no ZFS) |
| Network | `/proc/net/dev`, `/sys/class/net` | psutil counters, link state and speed |
| IPs | default-route address, NetBird, public IP from `api.ipify.org` every 15 min | same |
| Temps | `sensors -j` | LibreHardwareMonitor |
| Power | UPS whole system; CPU from RAPL; drives = spinning/standby × watts (~ estimate); other = the rest | UPS whole system; CPU from LibreHardwareMonitor; drives = count × watts; other = the rest |

## How it behaves

- Every 2 s: CPU, cores, network, clock, and one point on each 5-minute graph. Every 10 s: memory, disks, temperatures, power/UPS, version/uptime, IP addresses.
- **Light/Dark button:** the screen clears the graphs when it changes page and sends its key code to the serial port. When the script receives anything, it resends every value and the stored graph history.
- **Unattended running:**
  - Every 60 s it resends everything, so a screen that was power-cycled fills in again by itself.
  - If the adapter is unplugged it keeps retrying every 5 s.
  - A failing sensor is logged once and doesn't stop the other values.
  - A second copy refuses to start.

## Things to check on the real screen

- **Baud rate:** the project uses `Baudrate: 4`, assumed to be **115200**. If nothing shows, try `--baud 57600` or `--baud 9600`.
- **Graph scale:** `curve_scale: "height"` sends graph points as 0…widget height in pixels. If the lines sit too low, too high or clip, try a number, for example `"curve_scale": 100` (0–100) or `200`.
- **Value colours:** core % and temperature values are meant to turn amber/red with their level. The script doesn't do that yet; the colour parameter format isn't documented. The bars under them already change colour by level.
