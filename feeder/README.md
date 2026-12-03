# NAS Dashboard feeder

`nasdash.py` reads live stats and sends them to the 960 × 320 screen over its serial port. Every value goes to the widget address listed in `addresses.json` (the same map as `docs/ADDRESS_MAP.md`); values that didn't change aren't resent.

Two modes:

| Mode | Where | What it sends |
|---|---|---|
| normal | the Unraid server | real stats: `/proc`, Unraid's `disks.ini`, `sensors -j`, `apcaccess`, Intel RAPL |
| `--demo` | anywhere (Windows, Linux) | realistic simulated values, to test the screen |

Only dependency: **pyserial**. Python 3.8 or newer.

## Test from Windows (demo data)

```powershell
py -m pip install pyserial
cd <repo>\feeder
py nasdash.py --demo --port COM5          # use the COM port of your USB-serial adapter
```

Device Manager → Ports (COM & LPT) shows the COM number. Stop with Ctrl+C.
`py nasdash.py --demo --dry-run --once` prints the frames without a screen attached.

## Run on Unraid (real data)

1. **Python + pyserial:** install Python 3 (NerdTools / Un-Get / "Python 3 for UNRAID" plugin), then
   `pip3 install pyserial`.
2. **Serial port:** plug in the adapter and run `ls -l /dev/serial/by-id/`. Use that `/dev/serial/by-id/...` path
   (it survives reboots; `/dev/ttyUSB0` can change).
3. **Config:** copy `config.example.json` to `config.json` and fill in:
   - `port`: the path from step 2.
   - `bays`: the serial number (Unraid's disk *id*) of the drive in each bay D1–D8, in cage order. Empty string = empty bay.
   - `ports`: your network interfaces (`ip -br link`), in the order they appear on screen.
   - `temps`: the 10 sensors in screen order. Run `sensors -j` and copy the chip name (wildcards allowed) and feature name for each. The last entry `hdd_max` uses Unraid's drive temperatures.
   - `ups_nominal_w`: only if `apcaccess` doesn't report `NOMPOWER`.
4. **Try it:** `python3 nasdash.py --dry-run --once` (prints what it would send), then `python3 nasdash.py`.
5. **Start at boot:** with the *User Scripts* plugin, add a script set to *At Startup of Array*:

   ```bash
   #!/bin/bash
   cd /boot/config/plugins/user.scripts/nasdash     # wherever you put the feeder folder
   python3 nasdash.py >> /var/log/nasdash.log 2>&1
   ```

## How it updates

- Every 2 s: CPU, cores, network, clock, and one point on each 5-minute graph.
- Every 10 s: memory, disks, temperatures, power/UPS, version/uptime, IP addresses.
- Power graph: one point every 26 s (1 hour across the graph).
- **Light/Dark button:** the screen clears trend graphs on every page change. The button sends its key code to the serial port, so when the script receives anything it resends every value and the stored graph history 0.4 s later.

## Things to check on the real screen

- **Baud rate:** the project uses `Baudrate: 4`, assumed to be **115200**. If nothing shows, try `--baud 57600` or `--baud 9600`.
- **Graph scale:** `curve_scale: "height"` sends graph points as 0…widget height in pixels. If the lines sit too low, too high or clip, try a number, for example `"curve_scale": 100` (0–100) or `200`.
- **Value colours:** core % and temperature values are meant to turn amber/red with their level. The script doesn't do that yet; the colour parameter format isn't documented. The bars under them already change colour by level.
