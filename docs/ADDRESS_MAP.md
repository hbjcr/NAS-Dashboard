# Main screen — variable address map

Two pages built from the design canvas (960 × 320): **Page0000 = dark theme** (start page) and **Page0001 = light theme**.
They have the same widgets at the same variable addresses, so values sent by the NAS show on whichever page is visible.
The Light/Dark button in the status bar (`button_0`, touch area: the right third of the status bar, x 640–960, y 0–30) jumps to the other page.
Everything static (captions, units, gridlines, dividing lines, bar tracks, decimal points) is baked into `Picture/0000.jpg` / `Picture/0001.jpg`.

## How the NAS script writes a value

Frame: `5A A5` · length · `10` (write) · address (2 bytes) · data · CRC. Length counts the bytes after it (command + address + data + CRC).
CRC is CRC-16/Modbus over command + address + data, sent low byte first — it matches the samples in the vendor demo (e.g. `5A A5 07 10 7001 003F EE D3` sets brightness).

- **Image number / Progress bar / Icon** — one 16-bit word (big-endian). **Text number** (core %, temperatures, 0x1400+) — one 16-bit word, at its own address (0x1400, 0x1402, …). Example: CPU total 18 % → `5A A5 07 10 1000 0012 61 0E`.
- **Decimals** (GHz, GB) are two image numbers: whole part and first decimal (the dot is in the background). 13.1 → `13` and `1`.
- **String label** — ASCII bytes, end with `00 00`, at most the characters listed.
- **Trend graph** — append points (0–100) to the channel buffer address `0xC00n`. The display does not keep curve data across page switches (including the theme toggle): resend the history after a page change.
- **Text number colour** (core %, temperatures) — write the colour to the widget's parameter address (green / amber / red by level).
- **Icon states:** 0 hollow ring (empty / down / no data yet) · 1 green · 2 amber · 3 red · 4 hidden.
- **Bars** are 0–100; every bar's empty track is in the background. The memory bar is three stacked bars: bar 1 = Apps+ZFS+Cached, bar 2 = Apps+ZFS, bar 3 = Apps (all as % of total RAM).
- **Fonts:** string labels and text numbers use fonts 30–35 in `FontBin/` (Inter Regular 10/13 px, Medium 11/12/13 px, SemiBold 12 px), generated in UI Editor's own font format. They hold ASCII plus the ° sign; Chinese characters are blank. Image numbers need no font.

## Status bar

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `sys_version` | String label (`label_0`) | `0x2000` |  | 10, 4, 112 × 17 | ASCII text, up to 16 characters |
| `sys_uptime` | String label (`label_1`) | `0x2010` |  | 130, 4, 98 × 17 | ASCII text, up to 14 characters |
| `rtc_date` | String label (`label_2`) | `0x2020` |  | 620, 0, 100 × 30 | ASCII text, up to 12 characters |
| `rtc_time` | String label (`label_3`) | `0x2030` |  | 750, 0, 100 × 30 | ASCII text, up to 8 characters |

## CPU

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `cpu_clock` | Text number (`number_0`) | `0x1400` | `0xFFFF` | 84, 30, 40 × 14 | GHz × 10 (42 shows 4.2) |
| `cpu_total` | Image number (`pngNumber_0`) | `0x1000` |  | 8, 47, 57 × 28 |  |
| `cpu_bar` | Progress bar (`progress_0`) | `0x1100` |  | 10, 78, 140 × 6 | 0–100 |
| `core_C0_pct` | Text number (`number_1`) | `0x1402` | `0x1300` | 253, 49, 57 × 17 | 0–999 (16-bit), shown with "%"; colour via parameter address |
| `core_C1_pct` | Text number (`number_2`) | `0x1404` | `0x1310` | 253, 74, 57 × 17 | 0–999 (16-bit), shown with "%"; colour via parameter address |
| `core_C2_pct` | Text number (`number_3`) | `0x1406` | `0x1320` | 253, 100, 57 × 17 | 0–999 (16-bit), shown with "%"; colour via parameter address |
| `core_C3_pct` | Text number (`number_4`) | `0x1408` | `0x1330` | 253, 126, 57 × 17 | 0–999 (16-bit), shown with "%"; colour via parameter address |
| `cpu_hist` | Trend graph (`curve_0`) | `0xC001` |  | 10, 88, 138 × 54 | channel 1 — write points to 0xC001 (0–100 scale) |
| `core_C0_spark` | Trend graph (`curve_1`) | `0xC002` |  | 191, 49, 82 × 17 | channel 2 — write points to 0xC002 (0–100 scale) |
| `core_C1_spark` | Trend graph (`curve_2`) | `0xC003` |  | 191, 74, 82 × 17 | channel 3 — write points to 0xC003 (0–100 scale) |
| `core_C2_spark` | Trend graph (`curve_3`) | `0xC004` |  | 191, 100, 82 × 17 | channel 4 — write points to 0xC004 (0–100 scale) |
| `core_C3_spark` | Trend graph (`curve_4`) | `0xC005` |  | 191, 126, 82 × 17 | channel 5 — write points to 0xC005 (0–100 scale) |

## Disks

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `disk_D1` | Progress bar (`progress_1`) | `0x1101` |  | 372, 58, 28 × 66 | 0–100 |
| `disk_D2` | Progress bar (`progress_2`) | `0x1102` |  | 404, 58, 28 × 66 | 0–100 |
| `disk_D3` | Progress bar (`progress_3`) | `0x1103` |  | 437, 58, 28 × 66 | 0–100 |
| `disk_D4` | Progress bar (`progress_4`) | `0x1104` |  | 470, 58, 28 × 66 | 0–100 |
| `disk_D5` | Progress bar (`progress_5`) | `0x1105` |  | 503, 58, 28 × 66 | 0–100 |
| `disk_D6` | Progress bar (`progress_6`) | `0x1106` |  | 536, 58, 28 × 66 | 0–100 |
| `disk_D7` | Progress bar (`progress_7`) | `0x1107` |  | 569, 58, 28 × 66 | 0–100 |
| `disk_D8` | Progress bar (`progress_8`) | `0x1108` |  | 602, 58, 28 × 66 | 0–100 |
| `health_D1` | Icon (`icon_0`) | `0x1200` |  | 382, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D2` | Icon (`icon_1`) | `0x1201` |  | 415, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D3` | Icon (`icon_2`) | `0x1202` |  | 448, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D4` | Icon (`icon_3`) | `0x1203` |  | 481, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D5` | Icon (`icon_4`) | `0x1204` |  | 514, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D6` | Icon (`icon_5`) | `0x1205` |  | 547, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D7` | Icon (`icon_6`) | `0x1206` |  | 580, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D8` | Icon (`icon_7`) | `0x1207` |  | 613, 150, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |

## Memory

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `mem_used_int` | Image number (`pngNumber_1`) | `0x1001` |  | 846, 31, 14 × 13 | whole part (value × 10 split by the script: int) |
| `mem_used_dec` | Image number (`pngNumber_2`) | `0x1002` |  | 864, 31, 7 × 13 | first decimal (0–9) |
| `mem_bar1` | Progress bar (`progress_9`) | `0x1109` |  | 650, 50, 300 × 22 | Apps+ZFS+Cached as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar2` | Progress bar (`progress_10`) | `0x110A` |  | 650, 50, 300 × 22 | Apps+ZFS as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar3` | Progress bar (`progress_11`) | `0x110B` |  | 650, 50, 300 × 22 | Apps as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_apps_int` | Image number (`pngNumber_3`) | `0x1003` |  | 886, 81, 18 × 16 | whole part (value × 10 split by the script: int) |
| `mem_apps_dec` | Image number (`pngNumber_4`) | `0x1004` |  | 908, 81, 9 × 16 | first decimal (0–9) |
| `mem_zfs_int` | Image number (`pngNumber_5`) | `0x1005` |  | 886, 102, 18 × 16 | whole part (value × 10 split by the script: int) |
| `mem_zfs_dec` | Image number (`pngNumber_6`) | `0x1006` |  | 908, 102, 9 × 16 | first decimal (0–9) |
| `mem_cached_int` | Image number (`pngNumber_7`) | `0x1007` |  | 886, 124, 18 × 16 | whole part (value × 10 split by the script: int) |
| `mem_cached_dec` | Image number (`pngNumber_8`) | `0x1008` |  | 908, 124, 9 × 16 | first decimal (0–9) |
| `mem_free_int` | Image number (`pngNumber_9`) | `0x1009` |  | 886, 145, 18 × 16 | whole part (value × 10 split by the script: int) |
| `mem_free_dec` | Image number (`pngNumber_10`) | `0x100A` |  | 908, 145, 9 × 16 | first decimal (0–9) |

## Network

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `net_down` | Image number (`pngNumber_11`) | `0x100B` |  | 22, 194, 60 × 22 |  |
| `net_up` | Image number (`pngNumber_12`) | `0x100C` |  | 97, 194, 60 × 22 |  |
| `port1_dot` | Icon (`icon_8`) | `0x1208` |  | 166, 198, 5 × 5 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port1_name` | String label (`label_4`) | `0x2040` |  | 174, 194, 27 × 15 | ASCII text, up to 6 characters |
| `port1_speed` | String label (`label_5`) | `0x2050` |  | 202, 194, 21 × 13 | ASCII text, up to 4 characters |
| `port1_down` | Image number (`pngNumber_13`) | `0x100D` |  | 242, 195, 28 × 12 |  |
| `port1_up` | Image number (`pngNumber_14`) | `0x100E` |  | 282, 195, 28 × 12 |  |
| `port1_share` | Progress bar (`progress_12`) | `0x110C` |  | 166, 208, 144 × 3 | 0–100 |
| `port2_dot` | Icon (`icon_9`) | `0x1209` |  | 166, 217, 5 × 5 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port2_name` | String label (`label_6`) | `0x2060` |  | 174, 212, 27 × 15 | ASCII text, up to 6 characters |
| `port2_speed` | String label (`label_7`) | `0x2070` |  | 202, 213, 23 × 13 | ASCII text, up to 4 characters |
| `port2_down` | Image number (`pngNumber_15`) | `0x100F` |  | 242, 213, 28 × 12 |  |
| `port2_up` | Image number (`pngNumber_16`) | `0x1010` |  | 282, 213, 28 × 12 |  |
| `port2_share` | Progress bar (`progress_13`) | `0x110D` |  | 166, 227, 144 × 3 | 0–100 |
| `port3_dot` | Icon (`icon_10`) | `0x120A` |  | 166, 236, 5 × 5 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port3_name` | String label (`label_8`) | `0x2080` |  | 174, 230, 27 × 15 | ASCII text, up to 6 characters |
| `port3_speed` | String label (`label_9`) | `0x2090` |  | 202, 232, 23 × 13 | ASCII text, up to 4 characters |
| `port3_down` | Image number (`pngNumber_17`) | `0x1011` |  | 242, 232, 28 × 12 |  |
| `port3_up` | Image number (`pngNumber_18`) | `0x1012` |  | 282, 232, 28 × 12 |  |
| `port3_share` | Progress bar (`progress_14`) | `0x110E` |  | 166, 246, 144 × 3 | 0–100 |
| `net_ip` | String label (`label_10`) | `0x20A0` |  | 219, 254, 91 × 14 | ASCII text, up to 15 characters |
| `net_gw` | String label (`label_11`) | `0x20B0` |  | 219, 268, 91 × 12 | ASCII text, up to 15 characters |
| `net_dns` | String label (`label_12`) | `0x20C0` |  | 219, 280, 91 × 14 | ASCII text, up to 15 characters |
| `net_netbird` | String label (`label_13`) | `0x20D0` |  | 219, 294, 91 × 14 | ASCII text, up to 15 characters |
| `net_hist_download` | Trend graph (`curve_5`) | `0xC006` |  | 10, 236, 142 × 52 | channel 6 — write points to 0xC006 (0–100 scale) |
| `net_hist_upload` | Trend graph (`curve_6`) | `0xC007` |  | 10, 236, 142 × 52 | channel 7 — write points to 0xC007 (0–100 scale) |

## Temps

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `temp1` | Text number (`number_5`) | `0x140A` | `0x1340` | 434, 195, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp1_bar` | Progress bar (`progress_15`) | `0x110F` |  | 330, 210, 144 × 3 | 0–100 |
| `temp2` | Text number (`number_6`) | `0x140C` | `0x1350` | 590, 195, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp2_bar` | Progress bar (`progress_16`) | `0x1110` |  | 486, 210, 144 × 3 | 0–100 |
| `temp3` | Text number (`number_7`) | `0x140E` | `0x1360` | 434, 216, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp3_bar` | Progress bar (`progress_17`) | `0x1111` |  | 330, 232, 144 × 3 | 0–100 |
| `temp4` | Text number (`number_8`) | `0x1410` | `0x1370` | 590, 216, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp4_bar` | Progress bar (`progress_18`) | `0x1112` |  | 486, 232, 144 × 3 | 0–100 |
| `temp5` | Text number (`number_9`) | `0x1412` | `0x1380` | 434, 238, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp5_bar` | Progress bar (`progress_19`) | `0x1113` |  | 330, 254, 144 × 3 | 0–100 |
| `temp6` | Text number (`number_10`) | `0x1414` | `0x1390` | 590, 238, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp6_bar` | Progress bar (`progress_20`) | `0x1114` |  | 486, 254, 144 × 3 | 0–100 |
| `temp7` | Text number (`number_11`) | `0x1416` | `0x13A0` | 434, 260, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp7_bar` | Progress bar (`progress_21`) | `0x1115` |  | 330, 275, 144 × 3 | 0–100 |
| `temp8` | Text number (`number_12`) | `0x1418` | `0x13B0` | 590, 260, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp8_bar` | Progress bar (`progress_22`) | `0x1116` |  | 486, 275, 144 × 3 | 0–100 |
| `temp9` | Text number (`number_13`) | `0x141A` | `0x13C0` | 434, 281, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp9_bar` | Progress bar (`progress_23`) | `0x1117` |  | 330, 296, 144 × 3 | 0–100 |
| `temp10` | Text number (`number_14`) | `0x141C` | `0x13D0` | 590, 281, 40 × 15 | 0–999 (16-bit), the ° is in the background; colour via parameter address |
| `temp10_bar` | Progress bar (`progress_24`) | `0x1118` |  | 486, 296, 144 × 3 | 0–100 |

## Power

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `power_total` | Image number (`pngNumber_19`) | `0x1013` |  | 649, 197, 57 × 28 |  |
| `ups_dot` | Icon (`icon_11`) | `0x120B` |  | 650, 280, 5 × 5 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `ups_state` | String label (`label_14`) | `0x20E0` |  | 686, 276, 59 × 13 | ASCII text, up to 11 characters |
| `ups_batt` | Image number (`pngNumber_20`) | `0x1014` |  | 754, 275, 24 × 14 |  |
| `ups_bar` | Progress bar (`progress_25`) | `0x1119` |  | 650, 291, 140 × 4 | 0–100 |
| `ups_runtime` | Image number (`pngNumber_21`) | `0x1015` |  | 747, 298, 21 × 13 |  |
| `part1_bar` | Icon (`icon_12`) | `0x120C` |  | 870, 200, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part1` | Image number (`pngNumber_22`) | `0x1016` |  | 926, 195, 24 × 14 |  |
| `part2_bar` | Icon (`icon_13`) | `0x120D` |  | 870, 213, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part2` | Image number (`pngNumber_23`) | `0x1017` |  | 926, 207, 24 × 14 |  |
| `part3_bar` | Icon (`icon_14`) | `0x120E` |  | 870, 226, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part3` | Image number (`pngNumber_24`) | `0x1018` |  | 926, 220, 24 × 14 |  |
| `part4_bar` | Icon (`icon_15`) | `0x120F` |  | 870, 238, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part4` | Image number (`pngNumber_25`) | `0x1019` |  | 926, 232, 24 × 14 |  |
| `part5_bar` | Icon (`icon_16`) | `0x1210` |  | 870, 250, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part5` | Image number (`pngNumber_26`) | `0x101A` |  | 926, 245, 24 × 14 |  |
| `part6_bar` | Icon (`icon_17`) | `0x1211` |  | 870, 263, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part6` | Image number (`pngNumber_27`) | `0x101B` |  | 926, 257, 24 × 14 |  |
| `part7_bar` | Icon (`icon_18`) | `0x1212` |  | 870, 276, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part7` | Image number (`pngNumber_28`) | `0x101C` |  | 926, 270, 24 × 14 |  |
| `part8_bar` | Icon (`icon_19`) | `0x1213` |  | 870, 288, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part8` | Image number (`pngNumber_29`) | `0x101D` |  | 926, 282, 24 × 14 |  |
| `part9_bar` | Icon (`icon_20`) | `0x1214` |  | 870, 300, 48 × 3 | share of total power in 5 % steps: 0–20 (value = percent ÷ 5) |
| `part9` | Image number (`pngNumber_30`) | `0x101E` |  | 926, 295, 24 × 14 |  |
| `power_hist` | Trend graph (`curve_7`) | `0xC008` |  | 651, 228, 138 × 25 | channel 8 — write points to 0xC008 (0–100 scale) |
