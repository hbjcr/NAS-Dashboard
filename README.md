# NAS Dashboard

A live status screen for an Unraid NAS, or a Windows PC, on a 960 × 320 UART touch display. The display is programmed with **UI Editor II V2.30**. A small Python script on the machine it monitors sends it real-time stats over a serial connection, and runs the same way on **Unraid/Linux and Windows**.

| Dark (start page) | Light |
|---|---|
| ![Dark theme](docs/preview_dark.png) | ![Light theme](docs/preview_light.png) |

**On the screen:** status bar (Unraid version, uptime, date, time, Light/Dark button), CPU (total, clock, 5-minute graph, 4 cores with sparklines), disks (8 bays: usage and health), memory (apps/Docker, ZFS ARC, cache, free), network (total down/up with graph, 3 interfaces, LAN/public/NetBird IPs), temperatures (7 sensors) and power (whole server, 1-hour graph, UPS, CPU/drives/other).

The two pages are identical except for their colours. Tapping **Light/Dark** in the top-right corner switches between them.

---

## What you need

| Part | Notes |
|---|---|
| A 960 × 320 UART touch display programmable with UI Editor II V2.30. This project uses EastRising's [ER-TFT4.58-1-5982](https://www.buydisplay.com/ips-4-58-inch-960x320-bar-type-hmi-display-intelligent-smart-uart-tft-lcd) (4.58", LT7689 controller) | Landscape, mounted upside down (the project rotates the image 180°). Links to everything used are under [Products and software used](#products-and-software-used) |
| Serial connection from the server to the display | A USB-to-serial (TTL UART) adapter, or the display's own USB-serial port if it has one. Check your display's datasheet for its UART voltage and power before wiring: TX → RX, RX → TX, GND → GND |
| Windows PC with UI Editor II V2.30 | To open, edit and build the project |
| The machine to monitor | **Unraid 7** with the *Python 3 for UNRAID* and *User Scripts* plugins (Community Apps). Other Linux works too, but disks come from Unraid's disk list. **Or Windows 10/11** with Python 3 and, for temperatures and CPU watts, LibreHardwareMonitor |
| Optional: UPS on apcupsd | Unraid's built-in UPS support, or apcupsd for Windows. It provides the whole-system watts, battery level and runtime. On Windows a USB UPS seen as a battery also gives battery level and runtime |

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

The feeder is one file, `feeder/nasdash.py`, and needs **Python 3.8 or newer**. What else it needs depends on the platform:

| System | Python | Packages | How |
|---|---|---|---|
| Windows | python.org installer (tick *Add python.exe to PATH*); check with `py -3 --version` | `pyserial`, `psutil` | `setup-windows.bat` and the other `.bat` files install them on first use. By hand: `py -3 -m pip install -r feeder\requirements.txt`. Run the script with `py -3 nasdash.py`, not plain `py`: plain `py` follows the script's `#!` line and can start a different Python (often the Microsoft Store one) that doesn't have the packages |
| Unraid | **Python 3 for UNRAID** plugin (Community Apps; `setup-unraid.sh` installs it); check with `python3 --version` | none | On Linux everything uses the standard library, including the serial port (`termios`). Nothing needs reinstalling after a reboot: Unraid keeps its system files in RAM, which wipes anything installed with pip |
| Other Linux | the distribution's `python3` | none | Same as Unraid |

`--dry-run` works anywhere without a serial port.

Outside Python, real mode reads these if they're available. Without them, the related values show 0 or "-":

| Source | For | Unraid | Windows |
|---|---|---|---|
| `sensors` (lm-sensors) | temperatures | Set up drivers with the *Dynamix System Temperature* plugin if `sensors` shows nothing | — |
| [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) + PawnIO driver | temperatures, CPU watts, real CPU clocks | — | `setup-windows.bat` installs both and turns on the web server |
| apcupsd (port 3551) | UPS status and whole-system watts | Built in; enable the UPS under *Settings → UPS Settings* | [apcupsd for Windows](http://www.apcupsd.org/), or a USB UPS Windows shows as a battery (no watts) |
| internet access | public IP (`api.ipify.org`) | ✓ | ✓ |

## 2. Try the screen with demo data

This tests the display and the serial link with simulated values, before any configuration. It works the same on any machine; on Windows:

1. Install Python (see *Python dependencies* above).
2. Connect the display and run `feeder\demo-windows.bat`. It finds the screen's COM port by itself; to choose one, add it, e.g. `demo-windows.bat COM5`. The first run installs the packages.

Every widget should start moving within a few seconds. Add `--debug` to see each frame sent and anything the display sends back. Tapping Light/Dark should print a `<- received` line.

## 3. Run it with real data

One step on each platform installs what's missing, detects the hardware and makes the feeder start by itself. Details are in **[feeder/README.md](feeder/README.md)**.

**Windows:** double-click `feeder\setup-windows.bat` and allow the administrator prompt. It installs the Python packages, the PawnIO driver and LibreHardwareMonitor (with its web server turned on), finds the screen's COM port and your adapters, drives and sensors, writes `config.json`, and starts the dashboard at every sign-in.

**Unraid:** in the terminal:

```bash
curl -sL https://github.com/hbjcr/NAS-Dashboard/archive/refs/heads/main.tar.gz | tar xz -C /tmp
bash /tmp/NAS-Dashboard-main/feeder/setup-unraid.sh
```

It installs the Python plugin if needed, copies the feeder to the flash drive, detects the hardware, writes `config.json`, and starts the feeder at every boot.

Both print what they found. Run them again any time; settings you put in `config.json` yourself are kept.

**There's nothing else to run afterwards:** setup leaves the feeder running in the background (no window) and it starts by itself at every sign-in or boot. To check it, stop or restart it, or watch it in a console, see [After setup](feeder/README.md#after-setup-its-already-running).

**To remove it:** `feeder\uninstall-windows.bat` on Windows, or `bash /boot/config/nasdash/uninstall-unraid.sh` on Unraid. Both stop the feeder and remove its autostart, and ask before removing anything other programs might use (LibreHardwareMonitor, the PawnIO driver, the Python plugin). See [Uninstall](feeder/README.md#uninstall).

Once running it needs no attention:
- Values refresh every 2 s (CPU, network, clock) or 10 s (the rest).
- Everything is resent every 60 s, after a Light/Dark tap, and when a disconnected adapter comes back.
- A failing sensor is logged once and doesn't stop the others.

The feeder README has a table of where each value comes from on each platform. Some sensors depend on hardware: not every board exposes a chipset, RAM, NIC or HBA temperature, and some CPUs don't report their watts. Unavailable values show 0.

---

## Products and software used

**Hardware and display tools** (EastRising, sold at buydisplay.com)

| | Link |
|---|---|
| Display: ER-TFT4.58-1-5982, 4.58" 320×960 bar-type HMI UART TFT (LT7689 controller) | [buydisplay.com](https://www.buydisplay.com/ips-4-58-inch-960x320-bar-type-hmi-display-intelligent-smart-uart-tft-lcd) |
| UI Editor II V2.30 and its user manual | Downloads section of the display's product page (above) |
| Debugging Board for UART HMI Display (USB connection, flashing over UART or SD card) | [buydisplay.com](https://www.buydisplay.com/debugging-board-for-uart-hmi-display) |
| 320×960 complete widget demo project (`Project_Widgets_960x320`), used as the reference for the widget formats | [buydisplay.com](https://www.buydisplay.com/chinese/blog/320x960-pixels.html) |
| UI Editor II tutorial videos (linked from the manual) | [buydisplay.com](https://www.buydisplay.com/blog/Tutorial-Video-Collection-for-UI-Editor-II.html) |

**Software**

| | What it's used for | Link |
|---|---|---|
| Unraid | the NAS operating system | [unraid.net](https://unraid.net/) |
| Python 3 for UNRAID (plugin) | Python on Unraid | [Community Apps](https://ca.unraid.net/apps/python-3-for-unraid-1yap4lr1a085yr) |
| Python | runs the feeder | [python.org](https://www.python.org/downloads/) |
| pyserial, psutil | serial port and system stats on Windows | [pyserial](https://pypi.org/project/pyserial/), [psutil](https://pypi.org/project/psutil/) |
| LibreHardwareMonitor | temperatures, CPU watts and clocks on Windows | [GitHub](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) |
| PawnIO | the driver LibreHardwareMonitor uses to read sensors | [pawnio.eu](https://pawnio.eu/) |
| apcupsd | UPS status and load | [apcupsd.org](http://www.apcupsd.org/) |
| NetBird | the VPN whose address the Network tile shows | [netbird.io](https://netbird.io/) |
| ipify | public IP lookup | [ipify.org](https://www.ipify.org/) |
| Inter | the typeface of the on-screen text (fonts 22–29) | [rsms.me/inter](https://rsms.me/inter/) |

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
| A temperature or power value stays 0 | Run `nasdash.py --list-sources` (Windows: `run-windows.bat sources`) and fix the matching `config.json` entry |
| Windows: all temperatures and CPU watts are 0 | Run `setup-windows.bat` again; it reinstalls and restarts LibreHardwareMonitor with its web server on. The log says so once when it can't reach it |
| Windows: `No module named 'serial'` or `'psutil'` | Start it with the `.bat` files or `py -3 nasdash.py`, not plain `py` (see *Python dependencies*) |
| Windows: the dashboard doesn't start after sign-in | Check `feeder\nasdash.log`, and that the *NAS Dashboard* task exists in Task Scheduler. Running `setup-windows.bat` again recreates it |
| Graphs empty after switching theme | The feeder resends them when the display reports the tap. Check with `--debug` that a `<- received` line appears |
