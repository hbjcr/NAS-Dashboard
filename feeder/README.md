# NAS Dashboard feeder

`nasdash.py` reads live stats and sends them to the 960 × 320 screen over its serial port. Every value goes to the widget address in `addresses.json` (the same map as `docs/ADDRESS_MAP.md`); values that didn't change aren't resent.

| Where | Data | Needs |
|---|---|---|
| Windows, for debugging | `--demo`: realistic simulated values | Python 3.8+ and pyserial (the .bat installs it) |
| Unraid, permanently | real stats: `/proc`, Unraid's `disks.ini`, `sensors -j`, `apcaccess`, RAPL | Python 3 only (the serial port is driven with the standard library) |

## Windows: debugging with demo data

1. Install Python from python.org (tick *Add python.exe to PATH*). The only package needed is pyserial: `py -3 -m pip install -r requirements.txt` (the batch file runs this the first time).
2. Plug in the screen and find its COM port: `demo-windows.bat list`, or Device Manager → Ports (COM & LPT). The batch file uses **COM3** unless you give another port; change `DEFAULT_PORT` at its top to make yours the default.
3. Run it:

   ```bat
   cd <repo>\feeder
   demo-windows.bat                 :: demo data on COM3
   demo-windows.bat COM5            :: demo data on another port
   demo-windows.bat --debug         :: also prints every frame sent and every byte the screen sends back
   ```

   Stop with Ctrl+C. Without a screen attached, `py -3 nasdash.py --demo --dry-run --once` prints the frames.

`--debug` is the tool for screen problems: tapping Light/Dark should print a `<- received` line, and every value change prints the exact frame sent. You can test the timing settings in `config.json` here before using them on Unraid.

## Unraid: permanent install

1. **Python:** install the **Python 3 for UNRAID** plugin from Community Apps (NerdTools is deprecated on Unraid 7). Nothing else: no pip packages, so nothing to reinstall after a reboot.
2. **Copy the feeder folder** to `/mnt/user/appdata/nasdash` (for example through the `appdata` share).
3. **Serial port:** plug in the adapter and run `python3 /mnt/user/appdata/nasdash/nasdash.py --list-ports`. Use the `/dev/serial/by-id/...` path it shows; unlike `/dev/ttyUSB0`, it stays the same across reboots.
4. **Config:** copy `config.example.json` to `config.json` in the same folder and fill in:
   - `port`: the path from step 3.
   - `bays`: the serial number (Unraid's disk *id*) of the drive in each bay D1–D8, in cage order. Empty string = empty bay.
   - `ports`: your network interfaces (`ip -br link`), in screen order.
   - `temps`: the 7 sensors in screen order (CPU, Chipset, Board, 10GbE, RAM, HBA, HDD max). Run `sensors -j` and copy the chip name (wildcards allowed) and feature name for each. `hdd_max` uses Unraid's drive temperatures.
   - `power_estimates`: watts per spinning and per standby drive. `other_w` is used only without a UPS.
   - `ups_nominal_w`: only if `apcaccess` doesn't report `NOMPOWER`.
5. **Try it:** `python3 nasdash.py --dry-run --once` prints what it would send; any value showing 0 points to a config entry to fix.
6. **Start at boot:** in the *User Scripts* plugin, add a script with the contents of `unraid-start.sh` and set its schedule to **At Startup of Array**. Run the same script by hand to start it now, or to restart after updating the files. The log is `/var/log/nasdash.log`; stop it with `pkill -f nasdash.py`.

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

## Power

Only what can actually be read: **CPU** from RAPL (measured), **Drives** from Unraid's spin state × the watts in `power_estimates` (estimate, shown with ~), and **Other** = whole server (UPS) − CPU − Drives.

## Things to check on the real screen

- **Baud rate:** the project uses `Baudrate: 4`, assumed to be **115200**. If nothing shows, try `--baud 57600` or `--baud 9600`.
- **Graph scale:** `curve_scale: "height"` sends graph points as 0…widget height in pixels. If the lines sit too low, too high or clip, try a number, for example `"curve_scale": 100` (0–100) or `200`.
- **Value colours:** core % and temperature values are meant to turn amber/red with their level. The script doesn't do that yet; the colour parameter format isn't documented. The bars under them already change colour by level.
