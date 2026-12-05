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
3. **Open** `NAS_Dashboard.uiprj` in UI Editor II V2.30 (right-click the editor → *Run as administrator*, as its manual recommends). You should see two pages, *Main screen dark* and *Main screen light*.
4. **Build:** *File → Build project*. The status window at the bottom logs each step and ends with `Make UartTFT-II_Flash.bin`. The result is **`UartTFT-II_Flash.bin`**, the image of everything the display shows: pages, pictures, icons and fonts. It's a build output, so Git ignores it. If it isn't at the top of the project folder, search the folder for that name.
5. **Optional check:** open the image in **UI_Emulator-II** (in the UI Editor download) to see the pages before touching the hardware.

### Load the image onto the display

The image goes into the display's external SPI flash. The display's controller firmware (`MCU_Code.bin`) is a separate file and doesn't need updating for this project. There are two ways to load the image:

**A. SD card** (no extra hardware; use this if your display has a card slot)

1. Format a microSD card as **FAT32**.
2. Create a folder named exactly **`UartTFT_Flash`** in the root of the card, and copy `UartTFT-II_Flash.bin` into it without renaming it. Folder and file names must match exactly; figure 14-4 in the UI Editor manual shows the layout.
3. **Power off** the display and insert the card. On LT168A-based displays it's the other way round: power on first, then insert the card into the debugging board.
4. **Power on.** The update starts by itself.
5. When the CRC check passes, the display asks you to remove the SD card. Remove it, and the display starts the dashboard.

**B. Over the UART port** (needs the vendor's debugging board, sold separately)

1. Connect the display to the debugging board, and the board's USB cable to the PC. On Windows 10 or later the driver installs by itself and a new COM port appears.
2. Start **LT_Uart_GUI** (included in the UI Editor download) and click **Open Comm**.
3. Under **Input File**, choose `UartTFT-II_Flash.bin` as the flash file.
4. Click **Update Flash**. Erasing and writing the SPI flash takes a little while.
5. Click **Run Uart Application**. The display starts the dashboard.

Reload the image after every change you build in UI Editor. The feeder needs no changes unless widget addresses change.

**Which controller?** The steps and limits differ between Levetop LT7689 and LT168A displays. If setting `Rotate` in the project settings turns the picture, as it does on the author's display, it's an LT7689. LT168A displays need different controller firmware to rotate.

The display settings in `NAS_Dashboard.ini` that matter:

| Setting | Value | Meaning |
|---|---|---|
| `Rotate` | `3` | Image rotated 180° (display mounted upside down). Touch follows the rotation |
| `AutoBL` | `0` | Never dim the backlight. With dimming on, the first touch only wakes the screen, so taps seemed to do nothing |
| `Baudrate` | `4` | Serial speed; the feeder assumes this means **115200** |
| `StartPage` | `0` | Starts on the dark page |

## Python dependencies

The feeder is one file, `feeder/nasdash.py`. It needs **Python 3.8 or newer** and nothing outside the standard library, except **pyserial on Windows**:

| System | Python | Packages | How |
|---|---|---|---|
| Windows | python.org installer (tick *Add python.exe to PATH*); check with `py -3 --version` | `pyserial` | `py -3 -m pip install -r feeder\requirements.txt`, then run the script with `py -3 nasdash.py`. Use `py -3`, not plain `py`: plain `py` follows the script's `#!` line and can start a different Python (often the Microsoft Store one) that doesn't have pyserial. `demo-windows.bat` handles all of this |
| Unraid | **Python 3 for UNRAID** plugin (Community Apps); check with `python3 --version` | none | On Linux the serial port is driven with the standard library (`termios`), so nothing needs reinstalling after a reboot. Unraid keeps its system files in RAM, which wipes anything installed with pip |
| Other Linux | the distribution's `python3` | none | Same as Unraid |

`--dry-run` works anywhere without a serial port or pyserial.

On the server, real mode also reads these command-line tools if they're there. Without them, the related values show 0 or "-":

| Tool | For | On Unraid |
|---|---|---|
| `sensors` (lm-sensors) | temperatures | Set up sensor drivers with the *Dynamix System Temperature* plugin if `sensors` shows nothing |
| `apcaccess` (apcupsd) | UPS status and whole-server watts | Built in; enable the UPS under *Settings → UPS Settings* |
| `ip` (iproute2) | LAN and NetBird addresses | Built in |
| internet access | public IP (`api.ipify.org`) | — |

## 2. Try it from a Windows PC (demo data)

This tests the display and the serial link before the server is involved.

1. Install Python (see *Python dependencies* above).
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
- **Variable addresses:** the user address range is 0x0000–0x5FFF on LT7689 and 0x0000–0x1FFF on LT168A (UI Editor manual, *Setting Limits*). This project uses 0x1000–0x20DF (plus the trend-graph buffers at 0xC001+), so it fits LT7689. On an LT168A the labels at 0x2000+ would have to move. A test page using 0x3000 wouldn't load here, so stay close to the ranges already in use.
- **String labels:** the background colour field comes before the text colour field. A label's box paints its background, so it must not overlap other text.
- **Images:** PNGs must be 8-bit RGBA; backgrounds are JPG.
- **Page names:** avoid parentheses.
- **Fonts:** a font only contains the characters it was generated with. The Inter fonts here hold ASCII and °.
- **Trend graphs** are cleared whenever the page changes. A sender has to resend the history (the feeder does).
- **New widgets:** add their addresses to `feeder/addresses.json` so the feeder can write them.

## Troubleshooting

| Symptom | Fix |
|---|---|
| The SD card update doesn't start | The card must be FAT32, with the folder named exactly `UartTFT_Flash` and the file named exactly as Make produced it. On LT7689 insert the card *before* powering on |
| Nothing changes on the display | Check the port (`--list-ports`) and wiring (TX ↔ RX). Try `--baud 57600` or `--baud 9600`. Run with `--debug` to confirm frames are going out |
| UI Editor crashes when opening a page or clicking a widget | More than 32 widgets of one type on a page, or the project is under Program Files (see step 1.2) |
| Notepad won't save a project file in place | Program Files permissions (see step 1.2) |
| Taps do nothing | Make sure backlight dimming is off (`AutoBL: 0`). The Light/Dark area is x 860–960, y 0–75 |
| Graphs are flat, too tall or clipped | Set `curve_scale` in `config.json`, e.g. `100` or `200` instead of `"height"` |
| A temperature or power value stays 0 | Run `sensors -j` or `apcaccess` on the server and fix the matching `config.json` entry |
| Graphs empty after switching theme | The feeder resends them when the display reports the tap. Check with `--debug` that a `<- received` line appears |
