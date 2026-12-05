# NAS Dashboard

A live status screen for an Unraid NAS on a 960 × 320 UART touch display. The display is programmed with **UI Editor II V2.30**, and a small Python script on the server sends it real-time stats over a serial connection.

| Dark (start page) | Light |
|---|---|
| ![Dark theme](docs/preview_dark.png) | ![Light theme](docs/preview_light.png) |

**On the screen:** status bar (Unraid version, uptime, date, time, Light/Dark button), CPU (total, clock, 5-minute graph, 4 cores with sparklines), disks (8 bays: usage and health), memory (apps/Docker, ZFS ARC, cache, free), network (total down/up with graph, 3 interfaces, LAN/public/NetBird IPs), temperatures (7 sensors) and power (whole server, 1-hour graph, UPS, CPU/drives/other).

The two pages are identical except for their colours. Tapping **Light/Dark** in the top-right corner switches between them.

---

## What you need

| Part | Notes |
|---|---|
| 960 × 320 UART TFT touch display programmable with UI Editor II (V2.30) | Landscape, mounted upside down (the project rotates the image 180°) |
| Serial connection from the server to the display | A USB-to-serial (TTL UART) adapter, or the display's own USB-serial port if it has one. Check your display's datasheet for its UART voltage and power before wiring: TX → RX, RX → TX, GND → GND |
| Windows PC with UI Editor II V2.30 | To open, edit and build the project |
| Unraid server | Unraid 7 with the *Python 3 for UNRAID* and *User Scripts* plugins (Community Apps). The script also runs on other Linux machines, but some data sources are Unraid's |
| Optional: UPS on apcupsd | Unraid's built-in UPS support. It provides the whole-server watts, battery level and runtime |

## Repository layout

| Path | What it is |
|---|---|
| `NAS_Dashboard.uiprj`, `NAS_Dashboard.ini` | The UI Editor project and its display settings |
| `Plugin/Page0000.cfg`, `Plugin/Page0001.cfg` | The dark and light pages: one widget per line |
| `Picture/` | Page backgrounds. Everything static (labels, units, grid lines, bar tracks) is part of these |
| `Icon/` | Digit images, bar fills and status dots used by the widgets |
| `FontBin/` | Fonts. 22–29 are Inter, generated in UI Editor's font format (ASCII plus °) |
| `feeder/` | The Python script that sends live values, plus its config, launchers and [README](feeder/README.md) |
| `docs/ADDRESS_MAP.md` | Every value: widget, variable address, position, format |
| `Command.txt`, `Gif/`, `MultiLanguage/`, `Needle/`, `WavBin/` | Standard UI Editor project files (sample commands, sounds) |

---

## 1. Load the project onto the display

1. **Get the files:** clone the repo, or download it as a ZIP and extract it.
2. **Pick a folder you can write to.** If you put the project under `C:\Program Files\...`, for example next to UI Editor's `Examples` folder, Windows redirects the editor's saves into a hidden VirtualStore copy. The editor then shows stale or mixed files and can crash. Either keep the project somewhere like `Documents\NAS Dashboard`, or give your user *Modify* rights on the folder from an administrator prompt:

   ```bat
   takeown /f "C:\Program Files\UI_Editor-II_V2.30\Examples\NAS Dashboard" /r /d y
   icacls "C:\Program Files\UI_Editor-II_V2.30\Examples\NAS Dashboard" /grant Users:(OI)(CI)M /t
   ```

   If you already used it there, delete `%LOCALAPPDATA%\VirtualStore\Program Files\UI_Editor-II_V2.30\Examples\NAS Dashboard`.
3. **Open** `NAS_Dashboard.uiprj` in UI Editor II V2.30. You should see two pages, *Main screen dark* and *Main screen light*.
4. **Build:** run *Make*. It writes the flash image `UartTFT-II_Flash.bin` (ignored by Git).
5. **Download** the image to the display the way your display's documentation describes for UI Editor II projects.

The display settings in `NAS_Dashboard.ini` that matter:

| Setting | Value | Meaning |
|---|---|---|
| `Rotate` | `3` | Image rotated 180° (display mounted upside down). Touch follows the rotation |
| `AutoBL` | `0` | Never dim the backlight. With dimming on, the first touch only wakes the screen, so taps seemed to do nothing |
| `Baudrate` | `4` | Serial speed; the feeder assumes this means **115200** |
| `StartPage` | `0` | Starts on the dark page |

## 2. Try it from a Windows PC (demo data)

This tests the display and the serial link before the server is involved.

1. Install Python from python.org (tick *Add python.exe to PATH*).
2. Connect the display. Find its COM port with `feeder\demo-windows.bat list` or in Device Manager → Ports (COM & LPT).
3. Run `feeder\demo-windows.bat` (it uses **COM3**; add your port if it's different, e.g. `demo-windows.bat COM5`). The first run installs pyserial.

Every widget should start moving within a few seconds. Add `--debug` to see each frame sent and anything the display sends back. Tapping Light/Dark should print a `<- received` line.

## 3. Run it on Unraid (real data)

Full details are in [feeder/README.md](feeder/README.md). In short:

1. Install **Python 3 for UNRAID** and **User Scripts** from Community Apps. No pip packages are needed: on Linux the script drives the serial port with Python's standard library.
2. Copy the `feeder` folder to `/mnt/user/appdata/nasdash`.
3. Find the port with `python3 /mnt/user/appdata/nasdash/nasdash.py --list-ports`. Use the `/dev/serial/by-id/...` path, which survives reboots.
4. Copy `config.example.json` to `config.json` and fill it in: the port, the drive serial number for each bay D1–D8, network interface names, and the `sensors -j` chip/feature for each temperature.
5. Check it with `python3 nasdash.py --dry-run --once`. Any value that stays 0 points to a config entry to fix.
6. In User Scripts, create a script from `unraid-start.sh` and schedule it **At Startup of Array**. Run it once by hand to start now. The log is `/var/log/nasdash.log`.

Once running it needs no attention:
- Values refresh every 2 s (CPU, network, clock) or 10 s (the rest).
- Everything is resent every 60 s, after a Light/Dark tap, and when a disconnected adapter comes back.
- A failing sensor is logged once and doesn't stop the others.

### Where each value comes from

| Tile | Source |
|---|---|
| Status bar | `/etc/unraid-version`, `/proc/uptime`, the server clock |
| CPU, cores | `/proc/stat`, `/proc/cpuinfo` |
| Disks | Unraid's `/var/local/emhttp/disks.ini` (usage, health colour, temperature, spin state), matched to bays by serial number |
| Memory | `/proc/meminfo` and ZFS ARC statistics |
| Network | `/proc/net/dev`, `/sys/class/net/*`. Public IP from `api.ipify.org` every 15 min. NetBird IP from the `wt0` interface |
| Temps | `sensors -j` (lm-sensors). *HDD max* = hottest drive from Unraid |
| Power | Whole server = UPS load × rated watts (`apcaccess`). CPU = Intel RAPL energy counter. Drives = spinning/standby count × watts from the config (an estimate, shown with ~). Other = the rest |

Some sensors depend on hardware: not every board exposes a chipset, RAM, NIC or HBA temperature to `sensors`, and RAPL is missing on some CPUs. Unavailable values show 0.

---

## Sending values from your own code

Each value is a write to one variable address. A frame is `5A A5` · length · `10` · address (2 bytes) · data · CRC-16/Modbus (low byte first), where the length counts everything after it. For example, CPU total = 18 % is `5A A5 07 10 1000 0012 61 0E`. Writing to `0x7000` switches page (`0` dark, `1` light).

[docs/ADDRESS_MAP.md](docs/ADDRESS_MAP.md) lists every widget with its address, size and format. `feeder/nasdash.py` (the `Screen` class) is a working reference implementation.

## Customising the layout

You can edit the pages in UI Editor directly. Change both pages the same way so they stay identical apart from colours. Limits found while building this project:

- **At most 32 widgets of one type per page.** A 33rd progress bar made the editor crash when the page was opened. That's why the power bars are icon widgets with 21 states.
- **Keep variable addresses below about 0x2300.** A page using 0x3000 wouldn't load.
- **String labels:** the background colour field comes before the text colour field. A label's box paints its background, so it must not overlap other text.
- **Images:** PNGs must be 8-bit RGBA; backgrounds are JPG.
- **Page names:** avoid parentheses.
- **Fonts:** a font only contains the characters it was generated with. The Inter fonts here hold ASCII and °.
- **Trend graphs** are cleared whenever the page changes. A sender has to resend the history (the feeder does).
- **New widgets:** add their addresses to `feeder/addresses.json` so the feeder can write them.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Nothing changes on the display | Check the port (`--list-ports`) and wiring (TX ↔ RX). Try `--baud 57600` or `--baud 9600`. Run with `--debug` to confirm frames are going out |
| UI Editor crashes when opening a page or clicking a widget | More than 32 widgets of one type on a page, or the project is under Program Files (see step 1.2) |
| Notepad won't save a project file in place | Program Files permissions (see step 1.2) |
| Taps do nothing | Make sure backlight dimming is off (`AutoBL: 0`). The Light/Dark area is x 860–960, y 0–75 |
| Graphs are flat, too tall or clipped | Set `curve_scale` in `config.json`, e.g. `100` or `200` instead of `"height"` |
| A temperature or power value stays 0 | Run `sensors -j` or `apcaccess` on the server and fix the matching `config.json` entry |
| Graphs empty after switching theme | The feeder resends them when the display reports the tap. Check with `--debug` that a `<- received` line appears |
