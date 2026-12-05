# NAS Dashboard feeder

`nasdash.py` reads live stats and sends them to the 960 × 320 screen over its serial port. Every value goes to the widget address in `addresses.json` (the same map as `docs/ADDRESS_MAP.md`); values that didn't change aren't resent.

It picks its data source by platform:

| Platform | Data | Needs |
|---|---|---|
| **Unraid** (or other Linux) | `/proc`, `/sys`, Unraid's `disks.ini`, `sensors -j`, RAPL, apcupsd | Python 3 only (standard library) |
| **Windows** | psutil (CPU, memory, drives, network, uptime), LibreHardwareMonitor (temperatures, CPU watts, clocks), apcupsd or a USB UPS | Python 3, pyserial and psutil (`requirements.txt`) |
| any, `--demo` | simulated values, to test the screen | as above |

Useful options: `--list-ports` (serial ports), `--list-sources` (adapter, drive and sensor names for `config.json`), `--dry-run --once` (print the frames for one update, no screen needed), `--debug` (print every frame sent and every byte received), `--log FILE`, `--page 0|1`.

---

## Windows

### 1. Install

1. Install Python from python.org and tick *Add python.exe to PATH*.
2. The batch files install `pyserial` and `psutil` into that Python on first use. To do it by hand: `py -3 -m pip install -r requirements.txt`. Always start the script with `py -3`, not plain `py`: plain `py` follows the script's `#!` line and can start a different Python (often the Microsoft Store one) that doesn't have the packages.
3. **For temperatures, CPU watts and real CPU clocks:** install [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) and run it as administrator. Turn on **Options → Remote Web Server → Run** (port 8085) and, to keep it running, *Options → Start Minimized* and *Run On Windows Startup*. Without it, those values show 0 and everything else still works.
4. **UPS (optional):** with [apcupsd for Windows](http://www.apcupsd.org/), the feeder reads status and load watts from its network server on port 3551. A UPS connected by USB that Windows shows as a battery gives charge, runtime and on-line/on-battery status, but not watts.

### 2. Test with demo data

```bat
cd <repo>\feeder
demo-windows.bat            :: COM3 by default (from config.windows.example.json)
demo-windows.bat COM5       :: another port
demo-windows.bat --debug    :: also prints every frame sent and every byte the screen sends back
run-windows.bat list        :: which COM ports exist
```

Tapping Light/Dark with `--debug` should print a `<- received` line.

### 3. Configure

Copy `config.windows.example.json` to `config.json`, then run `run-windows.bat sources`. It lists your network adapters, drives, LibreHardwareMonitor sensors and UPS, with the exact names to use:

- `port`: the screen's COM port.
- `ports`: network adapters in screen order, e.g. `{"name": "Ethernet", "label": "eth0"}`. The label is what the screen shows, up to 6 characters.
- `bays`: a drive letter per bay D1–D8 (`"C:\\"`), or `{"path": "D:\\", "temp": "<sensor pattern>"}` to also show that drive's temperature. `""` = empty bay.
- `temps`: the 7 screen slots (CPU, Chipset, Board, 10GbE, RAM, HBA, HDD max). Each `lhm` pattern matches a sensor path like `Intel Core i5-12600K/Temperatures/CPU Package`, or its id like `/intelcpu/0/temperature/0`. `*` is a wildcard, and the hottest match is shown. `hdd_max` = the hottest bay. On a PC, point slots at whatever you have, such as the GPU or VRM, or leave them unmatched (0).
- `lhm_cpu_power`, `lhm_cpu_clock`: patterns for CPU package watts and core clocks. The defaults cover Intel and AMD.

### 4. Run with real data

```bat
run-windows.bat             :: real data from this PC, in a console window
```

### 5. Start automatically

`install-windows-task.bat` creates a *NAS Dashboard* task that starts the feeder, without a window, every time you sign in. It starts it right away too. Messages go to `nasdash.log` in this folder. `remove-windows-task.bat` stops and removes it.

---

## Unraid

1. **Python:** install the **Python 3 for UNRAID** plugin from Community Apps (NerdTools is deprecated on Unraid 7). Nothing else: no pip packages, so nothing to reinstall after a reboot.
2. **Copy the feeder folder** to `/mnt/user/appdata/nasdash` (for example through the `appdata` share).
3. **Serial port:** plug in the adapter and run `python3 /mnt/user/appdata/nasdash/nasdash.py --list-ports`. Use the `/dev/serial/by-id/...` path it shows; unlike `/dev/ttyUSB0`, it stays the same across reboots.
4. **Config:** copy `config.example.json` to `config.json` and run `python3 nasdash.py --list-sources`. It lists your interfaces, the disk ids from Unraid, every `sensors` temperature and the UPS. Fill in:
   - `port`: the path from step 3.
   - `bays`: the disk id (serial) of the drive in each bay D1–D8, in cage order. Empty string = empty bay.
   - `ports`: interface names in screen order (`"eth0"`, or `{"name": "bond0", "label": "lan"}`).
   - `temps`: chip (wildcards allowed) and feature for each of the 7 slots. `hdd_max` uses Unraid's drive temperatures.
   - `power_estimates`: watts per spinning and per standby drive. `other_w` is used only without a UPS.
   - `ups_nominal_w`: only if apcupsd doesn't report `NOMPOWER`.
5. **Try it:** `python3 nasdash.py --dry-run --once` prints what it would send. Any value showing 0 points to a config entry to fix.
6. **Start at boot:** in the *User Scripts* plugin, add a script with the contents of `unraid-start.sh` and set its schedule to **At Startup of Array**. Run the same script by hand to start it now, or to restart after updating the files. The log is `/var/log/nasdash.log`; stop it with `pkill -f nasdash.py`.

---

## Where each value comes from

| Tile | Unraid | Windows |
|---|---|---|
| Status bar | `/etc/unraid-version`, `/proc/uptime` | Windows version and edition, boot time |
| CPU, cores, clock | `/proc/stat`, `/proc/cpuinfo` | psutil; real clocks from LibreHardwareMonitor (Windows itself only reports the base clock) |
| Disks | `disks.ini`: usage, health, temperature, spin state | psutil usage per drive letter; temperature from LibreHardwareMonitor; health always green |
| Memory | `/proc/meminfo`, ZFS ARC | psutil: in use, standby cache, free (no ZFS) |
| Network | `/proc/net/dev`, `/sys/class/net` | psutil counters, link state and speed |
| IPs | `ip` (LAN, NetBird `wt0`), public IP from `api.ipify.org` | the default-route address, NetBird adapter, public IP from `api.ipify.org` |
| Temps | `sensors -j` | LibreHardwareMonitor |
| Power | UPS (apcupsd) whole system; CPU from RAPL; drives = spinning/standby × watts; other = the rest | UPS (apcupsd) whole system; CPU package from LibreHardwareMonitor; drives = count × watts; other = the rest |
| UPS | apcupsd (network server, else `apcaccess`) | apcupsd for Windows, else a USB UPS seen as a battery |

## How it behaves

- Every 2 s: CPU, cores, network, clock, and one point on each 5-minute graph.
- Every 10 s: memory, disks, temperatures, power/UPS, version/uptime, IP addresses. The public IP is checked every 15 min.
- Power graph: one point every 26 s (1 hour across the graph).
- **Light/Dark button:** the screen clears the graphs when it changes page. It also sends its key code to the serial port, so when the script receives anything it resends every value and the stored graph history.
- **Unattended running:**
  - Every 60 s (`full_refresh_s`) it resends everything, so a screen that was power-cycled fills in again by itself.
  - If the adapter is unplugged it keeps retrying every 5 s and resends everything once the adapter is back.
  - A failing sensor is logged once and doesn't stop the other values.
  - A second copy refuses to start.

## Things to check on the real screen

- **Baud rate:** the project uses `Baudrate: 4`, assumed to be **115200**. If nothing shows, try `--baud 57600` or `--baud 9600`.
- **Graph scale:** `curve_scale: "height"` sends graph points as 0…widget height in pixels. If the lines sit too low, too high or clip, try a number, for example `"curve_scale": 100` (0–100) or `200`.
- **Value colours:** core % and temperature values are meant to turn amber/red with their level. The script doesn't do that yet; the colour parameter format isn't documented. The bars under them already change colour by level.
