# Main screen — variable address map

Generated from the design canvas for `Plugin/Page0000.cfg` (960 × 320). Every live value on the main screen is one widget below; everything else (labels, units, gridlines, panel frames, bar tracks) is baked into `Picture/0000.jpg`.

## How the NAS script writes a value

Frame: `5A A5` · length · `10` (write) · address (2 bytes) · data · CRC. Length counts the bytes after it (command + address + data + CRC). CRC is CRC-16/Modbus over command + address + data, sent low byte first — it matches the samples in the repo (e.g. `5A A5 07 10 7001 003F EE D3` sets brightness).

- **Image number / Text number / Progress bar / Icon** — one 16-bit word (big-endian). Example: CPU total 18 % → `5A A5 07 10 1002 0012 C0 CE`.
- **Decimals** (GHz, GB) are split in two image numbers: whole part and first decimal (the dot is in the background). 13.1 → `13` and `1`.
- **String label** — ASCII bytes, end with `00 00`, at most the characters listed.
- **Trend graph** — append points (0–100) to the channel buffer address `0xC00n`, as in the demo's "Buffer Curve" commands. The display does not keep curve data across page switches; resend history after a page change.
- **Text number colour** (core %, temperatures) — write the colour to the widget's parameter address (green / amber / red by level).
- **Icon states:** 0 hollow grey ring (empty / stopped / down / no data yet) · 1 green · 2 amber · 3 red · 4 hidden.
- **Bars** are 0–100. The memory bar is three stacked bars: bar 1 = Apps+ZFS+Cached, bar 2 = Apps+ZFS, bar 3 = Apps (all as % of total RAM).
- **Unused slots** (arrays/pools/VMs beyond what exists): blank the label (`00 00`), icon 4 (hidden), bar 0 (the empty track stays visible, like every other bar).

## Status bar

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `sys_version` | String label (`label_0`) | `0x2000` |  | 10, 6, 112 × 16 | ASCII text, up to 16 characters |
| `sys_uptime` | String label (`label_1`) | `0x2010` |  | 99, 6, 98 × 16 | ASCII text, up to 14 characters |
| `rtc_date` | String label (`label_2`) | `0x2020` |  | 764, 6, 112 × 16 | ASCII text, up to 16 characters |
| `rtc_time` | String label (`label_3`) | `0x2030` |  | 888, 6, 62 × 16 | ASCII text, up to 8 characters |

## CPU

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `cpu_clock_int` | Image number (`pngNumber_0`) | `0x1000` |  | 79, 32, 6 × 12 | whole part (value × 10 split by the script: int) |
| `cpu_clock_dec` | Image number (`pngNumber_1`) | `0x1001` |  | 88, 32, 6 × 12 | first decimal (0–9) |
| `cpu_total` | Image number (`pngNumber_2`) | `0x1002` |  | 10, 45, 42 × 21 |  |
| `cpu_bar` | Progress bar (`progress_0`) | `0x1100` |  | 10, 66, 106 × 6 | 0–100 |
| `core_C0_pct` | Text number (`number_0`) | `0x1003` | `0x1300` | 199, 49, 33 × 13 | 0–999, shown with "%"; colour via parameter address |
| `core_C1_pct` | Text number (`number_1`) | `0x1004` | `0x1310` | 199, 74, 33 × 13 | 0–999, shown with "%"; colour via parameter address |
| `core_C2_pct` | Text number (`number_2`) | `0x1005` | `0x1320` | 199, 100, 33 × 13 | 0–999, shown with "%"; colour via parameter address |
| `core_C3_pct` | Text number (`number_3`) | `0x1006` | `0x1330` | 199, 126, 33 × 13 | 0–999, shown with "%"; colour via parameter address |
| `cpu_hist` | Trend graph (`curve_0`) | `0xC001` |  | 10, 74, 105 × 54 | channel 1 — write points to 0xC001 (0–100 scale) |
| `core_C0_spark` | Trend graph (`curve_1`) | `0xC002` |  | 143, 47, 62 × 17 | channel 2 — write points to 0xC002 (0–100 scale) |
| `core_C1_spark` | Trend graph (`curve_2`) | `0xC003` |  | 143, 72, 62 × 17 | channel 3 — write points to 0xC003 (0–100 scale) |
| `core_C2_spark` | Trend graph (`curve_3`) | `0xC004` |  | 143, 98, 62 × 17 | channel 4 — write points to 0xC004 (0–100 scale) |
| `core_C3_spark` | Trend graph (`curve_4`) | `0xC005` |  | 143, 124, 62 × 17 | channel 5 — write points to 0xC005 (0–100 scale) |

## Memory

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `mem_used_int` | Image number (`pngNumber_3`) | `0x1007` |  | 383, 32, 12 × 12 | whole part (value × 10 split by the script: int) |
| `mem_used_dec` | Image number (`pngNumber_4`) | `0x1008` |  | 398, 32, 6 × 12 | first decimal (0–9) |
| `mem_bar1` | Progress bar (`progress_1`) | `0x1101` |  | 249, 46, 222 × 20 | Apps+ZFS+Cached as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar2` | Progress bar (`progress_2`) | `0x1102` |  | 249, 46, 222 × 20 | Apps+ZFS as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar3` | Progress bar (`progress_3`) | `0x1103` |  | 249, 46, 222 × 20 | Apps as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_apps_int` | Image number (`pngNumber_5`) | `0x1009` |  | 415, 73, 16 × 14 | whole part (value × 10 split by the script: int) |
| `mem_apps_dec` | Image number (`pngNumber_6`) | `0x100A` |  | 435, 73, 8 × 14 | first decimal (0–9) |
| `mem_zfs_int` | Image number (`pngNumber_7`) | `0x100B` |  | 415, 96, 16 × 14 | whole part (value × 10 split by the script: int) |
| `mem_zfs_dec` | Image number (`pngNumber_8`) | `0x100C` |  | 435, 96, 8 × 14 | first decimal (0–9) |
| `mem_cached_int` | Image number (`pngNumber_9`) | `0x100D` |  | 415, 120, 16 × 14 | whole part (value × 10 split by the script: int) |
| `mem_cached_dec` | Image number (`pngNumber_10`) | `0x100E` |  | 435, 120, 8 × 14 | first decimal (0–9) |
| `mem_free_int` | Image number (`pngNumber_11`) | `0x100F` |  | 415, 143, 16 × 14 | whole part (value × 10 split by the script: int) |
| `mem_free_dec` | Image number (`pngNumber_12`) | `0x1010` |  | 435, 143, 8 × 14 | first decimal (0–9) |

## Storage — disks

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `disk_D1` | Progress bar (`progress_4`) | `0x1104` |  | 519, 60, 19 × 66 | 0–100 |
| `disk_D2` | Progress bar (`progress_5`) | `0x1105` |  | 540, 60, 19 × 66 | 0–100 |
| `disk_D3` | Progress bar (`progress_6`) | `0x1106` |  | 562, 60, 19 × 66 | 0–100 |
| `disk_D4` | Progress bar (`progress_7`) | `0x1107` |  | 583, 60, 19 × 66 | 0–100 |
| `disk_D5` | Progress bar (`progress_8`) | `0x1108` |  | 605, 60, 19 × 66 | 0–100 |
| `disk_D6` | Progress bar (`progress_9`) | `0x1109` |  | 626, 60, 19 × 66 | 0–100 |
| `disk_D7` | Progress bar (`progress_10`) | `0x110A` |  | 648, 60, 19 × 66 | 0–100 |
| `disk_D8` | Progress bar (`progress_11`) | `0x110B` |  | 669, 60, 19 × 66 | 0–100 |
| `health_D1` | Icon (`icon_0`) | `0x1200` |  | 525, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D2` | Icon (`icon_1`) | `0x1201` |  | 547, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D3` | Icon (`icon_2`) | `0x1202` |  | 568, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D4` | Icon (`icon_3`) | `0x1203` |  | 590, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D5` | Icon (`icon_4`) | `0x1204` |  | 611, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D6` | Icon (`icon_5`) | `0x1205` |  | 632, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D7` | Icon (`icon_6`) | `0x1206` |  | 654, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D8` | Icon (`icon_7`) | `0x1207` |  | 675, 144, 7 × 7 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |

## Storage — arrays

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `array1_dot` | Icon (`icon_8`) | `0x1208` |  | 698, 50, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array1_name` | String label (`label_4`) | `0x2040` |  | 706, 48, 66 × 12 | ASCII text, up to 12 characters |
| `array1_pct` | Image number (`pngNumber_13`) | `0x1011` |  | 788, 48, 21 × 12 |  |
| `array1_bar` | Progress bar (`progress_12`) | `0x110C` |  | 698, 60, 121 × 4 | 0–100 |
| `array2_dot` | Icon (`icon_9`) | `0x1209` |  | 698, 69, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array2_name` | String label (`label_5`) | `0x2050` |  | 706, 66, 66 × 12 | ASCII text, up to 12 characters |
| `array2_pct` | Image number (`pngNumber_14`) | `0x1012` |  | 788, 66, 21 × 12 |  |
| `array2_bar` | Progress bar (`progress_13`) | `0x110D` |  | 698, 78, 121 × 4 | 0–100 |
| `array3_dot` | Icon (`icon_10`) | `0x120A` |  | 698, 88, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array3_name` | String label (`label_6`) | `0x2060` |  | 706, 84, 66 × 12 | ASCII text, up to 12 characters |
| `array3_pct` | Image number (`pngNumber_15`) | `0x1013` |  | 788, 84, 21 × 12 |  |
| `array3_bar` | Progress bar (`progress_14`) | `0x110E` |  | 698, 97, 121 × 4 | 0–100 |
| `array4_dot` | Icon (`icon_11`) | `0x120B` |  | 698, 106, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array4_name` | String label (`label_7`) | `0x2070` |  | 706, 103, 66 × 12 | ASCII text, up to 12 characters |
| `array4_pct` | Image number (`pngNumber_16`) | `0x1014` |  | 788, 103, 21 × 12 |  |
| `array4_bar` | Progress bar (`progress_15`) | `0x110F` |  | 698, 116, 121 × 4 | 0–100 |
| `array5_dot` | Icon (`icon_12`) | `0x120C` |  | 698, 124, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array5_name` | String label (`label_8`) | `0x2080` |  | 706, 122, 66 × 12 | ASCII text, up to 12 characters |
| `array5_pct` | Image number (`pngNumber_17`) | `0x1015` |  | 788, 122, 21 × 12 |  |
| `array5_bar` | Progress bar (`progress_16`) | `0x1110` |  | 698, 134, 121 × 4 | 0–100 |

## Storage — pools

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `pool1_dot` | Icon (`icon_13`) | `0x120D` |  | 829, 50, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool1_name` | String label (`label_9`) | `0x2090` |  | 837, 48, 66 × 12 | ASCII text, up to 12 characters |
| `pool1_pct` | Image number (`pngNumber_18`) | `0x1016` |  | 919, 48, 21 × 12 |  |
| `pool1_bar` | Progress bar (`progress_17`) | `0x1111` |  | 829, 60, 121 × 4 | 0–100 |
| `pool2_dot` | Icon (`icon_14`) | `0x120E` |  | 829, 69, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool2_name` | String label (`label_10`) | `0x20A0` |  | 837, 66, 66 × 12 | ASCII text, up to 12 characters |
| `pool2_pct` | Image number (`pngNumber_19`) | `0x1017` |  | 919, 66, 21 × 12 |  |
| `pool2_bar` | Progress bar (`progress_18`) | `0x1112` |  | 829, 78, 121 × 4 | 0–100 |
| `pool3_dot` | Icon (`icon_15`) | `0x120F` |  | 829, 88, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool3_name` | String label (`label_11`) | `0x20B0` |  | 837, 84, 66 × 12 | ASCII text, up to 12 characters |
| `pool3_pct` | Image number (`pngNumber_20`) | `0x1018` |  | 919, 84, 21 × 12 |  |
| `pool3_bar` | Progress bar (`progress_19`) | `0x1113` |  | 829, 97, 121 × 4 | 0–100 |
| `pool4_dot` | Icon (`icon_16`) | `0x1210` |  | 829, 106, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool4_name` | String label (`label_12`) | `0x20C0` |  | 837, 103, 66 × 12 | ASCII text, up to 12 characters |
| `pool4_pct` | Image number (`pngNumber_21`) | `0x1019` |  | 919, 103, 21 × 12 |  |
| `pool4_bar` | Progress bar (`progress_20`) | `0x1114` |  | 829, 116, 121 × 4 | 0–100 |
| `pool5_dot` | Icon (`icon_17`) | `0x1211` |  | 829, 124, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool5_name` | String label (`label_13`) | `0x20D0` |  | 837, 122, 66 × 12 | ASCII text, up to 12 characters |
| `pool5_pct` | Image number (`pngNumber_22`) | `0x101A` |  | 919, 122, 21 × 12 |  |
| `pool5_bar` | Progress bar (`progress_21`) | `0x1115` |  | 829, 134, 121 × 4 | 0–100 |

## Network

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `net_down` | Image number (`pngNumber_23`) | `0x101B` |  | 21, 194, 36 × 14 |  |
| `net_up` | Image number (`pngNumber_24`) | `0x101C` |  | 73, 194, 36 × 14 |  |
| `port1_dot` | Icon (`icon_18`) | `0x1212` |  | 101, 194, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port1_name` | String label (`label_14`) | `0x20E0` |  | 108, 191, 33 × 12 | ASCII text, up to 6 characters |
| `port1_speed` | String label (`label_15`) | `0x20F0` |  | 132, 192, 19 × 11 | ASCII text, up to 4 characters |
| `port1_down` | Image number (`pngNumber_25`) | `0x101D` |  | 170, 191, 24 × 12 |  |
| `port1_up` | Image number (`pngNumber_26`) | `0x101E` |  | 208, 191, 24 × 12 |  |
| `port1_share` | Progress bar (`progress_22`) | `0x1116` |  | 101, 204, 131 × 4 | 0–100 |
| `port2_dot` | Icon (`icon_19`) | `0x1213` |  | 101, 212, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port2_name` | String label (`label_16`) | `0x2100` |  | 108, 209, 33 × 12 | ASCII text, up to 6 characters |
| `port2_speed` | String label (`label_17`) | `0x2110` |  | 132, 210, 21 × 11 | ASCII text, up to 4 characters |
| `port2_down` | Image number (`pngNumber_27`) | `0x101F` |  | 170, 209, 24 × 12 |  |
| `port2_up` | Image number (`pngNumber_28`) | `0x1020` |  | 208, 209, 24 × 12 |  |
| `port2_share` | Progress bar (`progress_23`) | `0x1117` |  | 101, 222, 131 × 4 | 0–100 |
| `port3_dot` | Icon (`icon_20`) | `0x1214` |  | 101, 230, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port3_name` | String label (`label_18`) | `0x2120` |  | 108, 227, 33 × 12 | ASCII text, up to 6 characters |
| `port3_speed` | String label (`label_19`) | `0x2130` |  | 132, 228, 21 × 11 | ASCII text, up to 4 characters |
| `port3_down` | Image number (`pngNumber_29`) | `0x1021` |  | 170, 227, 24 × 12 |  |
| `port3_up` | Image number (`pngNumber_30`) | `0x1022` |  | 208, 227, 24 × 12 |  |
| `port3_share` | Progress bar (`progress_24`) | `0x1118` |  | 101, 240, 131 × 4 | 0–100 |
| `net_ip` | String label (`label_20`) | `0x2140` |  | 150, 252, 82 × 12 | ASCII text, up to 15 characters |
| `net_gw` | String label (`label_21`) | `0x2150` |  | 150, 266, 82 × 12 | ASCII text, up to 15 characters |
| `net_dns` | String label (`label_22`) | `0x2160` |  | 150, 279, 82 × 12 | ASCII text, up to 15 characters |
| `net_netbird` | String label (`label_23`) | `0x2170` |  | 150, 292, 82 × 12 | ASCII text, up to 15 characters |
| `net_hist_download` | Trend graph (`curve_5`) | `0xC006` |  | 10, 210, 83 × 63 | channel 6 — write points to 0xC006 (0–100 scale) |
| `net_hist_upload` | Trend graph (`curve_6`) | `0xC007` |  | 10, 210, 83 × 63 | channel 7 — write points to 0xC007 (0–100 scale) |

## Temps & fans

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `temp1` | Text number (`number_4`) | `0x1023` | `0x1340` | 285, 192, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp1_bar` | Progress bar (`progress_25`) | `0x1119` |  | 249, 204, 61 × 4 | 0–100 |
| `temp2` | Text number (`number_5`) | `0x1024` | `0x1350` | 352, 192, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp2_bar` | Progress bar (`progress_26`) | `0x111A` |  | 315, 204, 61 × 4 | 0–100 |
| `temp3` | Text number (`number_6`) | `0x1025` | `0x1360` | 285, 210, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp3_bar` | Progress bar (`progress_27`) | `0x111B` |  | 249, 222, 61 × 4 | 0–100 |
| `temp4` | Text number (`number_7`) | `0x1026` | `0x1370` | 352, 210, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp4_bar` | Progress bar (`progress_28`) | `0x111C` |  | 315, 222, 61 × 4 | 0–100 |
| `temp5` | Text number (`number_8`) | `0x1027` | `0x1380` | 285, 227, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp5_bar` | Progress bar (`progress_29`) | `0x111D` |  | 249, 240, 61 × 4 | 0–100 |
| `temp6` | Text number (`number_9`) | `0x1028` | `0x1390` | 352, 227, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp6_bar` | Progress bar (`progress_30`) | `0x111E` |  | 315, 240, 61 × 4 | 0–100 |
| `temp7` | Text number (`number_10`) | `0x1029` | `0x13A0` | 285, 244, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp7_bar` | Progress bar (`progress_31`) | `0x111F` |  | 249, 257, 61 × 4 | 0–100 |
| `temp8` | Text number (`number_11`) | `0x102A` | `0x13B0` | 352, 244, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp8_bar` | Progress bar (`progress_32`) | `0x1120` |  | 315, 257, 61 × 4 | 0–100 |
| `temp9` | Text number (`number_12`) | `0x102B` | `0x13C0` | 285, 262, 25 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp9_bar` | Progress bar (`progress_33`) | `0x1121` |  | 249, 274, 61 × 4 | 0–100 |
| `temp10` | Text number (`number_13`) | `0x102C` | `0x13D0` | 358, 262, 19 × 12 | 0–999, shown with "°"; colour via parameter address |
| `temp10_bar` | Progress bar (`progress_34`) | `0x1122` |  | 315, 274, 61 × 4 | 0–100 |
| `fan1_bar` | Progress bar (`progress_35`) | `0x1123` |  | 414, 198, 26 × 4 | 0–100 |
| `fan1` | Image number (`pngNumber_31`) | `0x102D` |  | 444, 194, 28 × 12 |  |
| `fan2_bar` | Progress bar (`progress_36`) | `0x1124` |  | 414, 212, 26 × 4 | 0–100 |
| `fan2` | Image number (`pngNumber_32`) | `0x102E` |  | 444, 208, 28 × 12 |  |
| `fan3_bar` | Progress bar (`progress_37`) | `0x1125` |  | 414, 225, 26 × 4 | 0–100 |
| `fan3` | Image number (`pngNumber_33`) | `0x102F` |  | 444, 222, 28 × 12 |  |
| `fan4_bar` | Progress bar (`progress_38`) | `0x1126` |  | 414, 239, 26 × 4 | 0–100 |
| `fan4` | Image number (`pngNumber_34`) | `0x1030` |  | 444, 235, 28 × 12 |  |
| `fan5_bar` | Progress bar (`progress_39`) | `0x1127` |  | 414, 252, 26 × 4 | 0–100 |
| `fan5` | Image number (`pngNumber_35`) | `0x1031` |  | 444, 248, 28 × 12 |  |
| `fan6_bar` | Progress bar (`progress_40`) | `0x1128` |  | 414, 266, 26 × 4 | 0–100 |
| `fan6` | Image number (`pngNumber_36`) | `0x1032` |  | 444, 262, 28 × 12 |  |
| `fan7_bar` | Progress bar (`progress_41`) | `0x1129` |  | 414, 279, 26 × 4 | 0–100 |
| `fan7` | Image number (`pngNumber_37`) | `0x1033` |  | 444, 276, 28 × 12 |  |

## Power

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `power_total` | Image number (`pngNumber_38`) | `0x1034` |  | 473, 192, 56 × 26 |  |
| `ups_dot` | Icon (`icon_21`) | `0x1215` |  | 488, 262, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `ups_state` | String label (`label_24`) | `0x2180` |  | 518, 260, 53 × 11 | ASCII text, up to 11 characters |
| `ups_batt` | Image number (`pngNumber_39`) | `0x1035` |  | 555, 260, 21 × 12 |  |
| `ups_bar` | Progress bar (`progress_42`) | `0x112A` |  | 488, 272, 98 × 4 | 0–100 |
| `ups_runtime` | Image number (`pngNumber_40`) | `0x1036` |  | 549, 278, 18 × 12 |  |
| `part1_bar` | Progress bar (`progress_43`) | `0x112B` |  | 647, 198, 40 × 4 | 0–100 |
| `part1` | Image number (`pngNumber_41`) | `0x1037` |  | 690, 194, 21 × 12 |  |
| `part2_bar` | Progress bar (`progress_44`) | `0x112C` |  | 647, 211, 40 × 4 | 0–100 |
| `part2` | Image number (`pngNumber_42`) | `0x1038` |  | 690, 208, 21 × 12 |  |
| `part3_bar` | Progress bar (`progress_45`) | `0x112D` |  | 647, 224, 40 × 4 | 0–100 |
| `part3` | Image number (`pngNumber_43`) | `0x1039` |  | 690, 220, 21 × 12 |  |
| `part4_bar` | Progress bar (`progress_46`) | `0x112E` |  | 647, 237, 40 × 4 | 0–100 |
| `part4` | Image number (`pngNumber_44`) | `0x103A` |  | 690, 234, 21 × 12 |  |
| `part5_bar` | Progress bar (`progress_47`) | `0x112F` |  | 647, 250, 40 × 4 | 0–100 |
| `part5` | Image number (`pngNumber_45`) | `0x103B` |  | 690, 246, 21 × 12 |  |
| `part6_bar` | Progress bar (`progress_48`) | `0x1130` |  | 647, 263, 40 × 4 | 0–100 |
| `part6` | Image number (`pngNumber_46`) | `0x103C` |  | 690, 260, 21 × 12 |  |
| `part7_bar` | Progress bar (`progress_49`) | `0x1131` |  | 647, 276, 40 × 4 | 0–100 |
| `part7` | Image number (`pngNumber_47`) | `0x103D` |  | 690, 272, 21 × 12 |  |
| `part8_bar` | Progress bar (`progress_50`) | `0x1132` |  | 647, 289, 40 × 4 | 0–100 |
| `part8` | Image number (`pngNumber_48`) | `0x103E` |  | 690, 286, 21 × 12 |  |
| `part9_bar` | Progress bar (`progress_51`) | `0x1133` |  | 647, 302, 40 × 4 | 0–100 |
| `part9` | Image number (`pngNumber_49`) | `0x103F` |  | 690, 298, 21 × 12 |  |
| `power_hist` | Trend graph (`curve_7`) | `0xC008` |  | 489, 216, 97 × 29 | channel 8 — write points to 0xC008 (0–100 scale) |

## Compute — Docker

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `docker_updates` | String label (`label_25`) | `0x2190` |  | 780, 179, 54 × 12 | ASCII text, up to 10 characters |
| `docker_run` | Image number (`pngNumber_50`) | `0x1040` |  | 727, 194, 26 × 19 |  |
| `docker_total` | Image number (`pngNumber_51`) | `0x1041` |  | 757, 201, 16 × 12 |  |
| `docker_ram_int` | Image number (`pngNumber_52`) | `0x1042` |  | 721, 216, 12 × 10 | whole part (value × 10 split by the script: int) |
| `docker_ram_dec` | Image number (`pngNumber_53`) | `0x1043` |  | 736, 216, 6 × 10 | first decimal (0–9) |
| `ctr1_name` | String label (`label_26`) | `0x21A0` |  | 728, 240, 52 × 12 | ASCII text, up to 12 characters |
| `ctr1_bar` | Progress bar (`progress_52`) | `0x1134` |  | 782, 244, 28 × 4 | 0–100 |
| `ctr1_cpu` | Image number (`pngNumber_54`) | `0x1044` |  | 804, 240, 21 × 12 |  |
| `ctr2_name` | String label (`label_27`) | `0x21B0` |  | 728, 253, 52 × 12 | ASCII text, up to 12 characters |
| `ctr2_bar` | Progress bar (`progress_53`) | `0x1135` |  | 782, 256, 28 × 4 | 0–100 |
| `ctr2_cpu` | Image number (`pngNumber_55`) | `0x1045` |  | 803, 253, 21 × 12 |  |
| `ctr3_name` | String label (`label_28`) | `0x21C0` |  | 728, 266, 52 × 12 | ASCII text, up to 12 characters |
| `ctr3_bar` | Progress bar (`progress_54`) | `0x1136` |  | 782, 269, 28 × 4 | 0–100 |
| `ctr3_cpu` | Image number (`pngNumber_56`) | `0x1046` |  | 803, 265, 21 × 12 |  |
| `ctr4_name` | String label (`label_29`) | `0x21D0` |  | 728, 278, 52 × 12 | ASCII text, up to 12 characters |
| `ctr4_bar` | Progress bar (`progress_55`) | `0x1137` |  | 782, 282, 28 × 4 | 0–100 |
| `ctr4_cpu` | Image number (`pngNumber_57`) | `0x1047` |  | 803, 278, 21 × 12 |  |
| `ctr5_name` | String label (`label_30`) | `0x21E0` |  | 728, 290, 52 × 12 | ASCII text, up to 12 characters |
| `ctr5_bar` | Progress bar (`progress_56`) | `0x1138` |  | 782, 294, 28 × 4 | 0–100 |
| `ctr5_cpu` | Image number (`pngNumber_58`) | `0x1048` |  | 803, 290, 21 × 12 |  |

## Compute — VMs

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `vm_run` | Image number (`pngNumber_59`) | `0x1049` |  | 843, 194, 13 × 19 |  |
| `vm_total` | Image number (`pngNumber_60`) | `0x104A` |  | 861, 201, 8 × 12 |  |
| `vm_ram` | Image number (`pngNumber_61`) | `0x104B` |  | 838, 216, 12 × 10 |  |
| `vm1_dot` | Icon (`icon_22`) | `0x1216` |  | 844, 243, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm1_name` | String label (`label_31`) | `0x21F0` |  | 851, 240, 45 × 12 | ASCII text, up to 12 characters |
| `vm1_bar` | Progress bar (`progress_57`) | `0x1139` |  | 898, 244, 28 × 4 | 0–100 |
| `vm1_cpu` | String label (`label_32`) | `0x2200` |  | 928, 240, 22 × 12 | ASCII text, up to 4 characters |
| `vm2_dot` | Icon (`icon_23`) | `0x1217` |  | 844, 256, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm2_name` | String label (`label_33`) | `0x2210` |  | 851, 253, 45 × 12 | ASCII text, up to 12 characters |
| `vm2_bar` | Progress bar (`progress_58`) | `0x113A` |  | 898, 256, 28 × 4 | 0–100 |
| `vm2_cpu` | String label (`label_34`) | `0x2220` |  | 928, 253, 22 × 12 | ASCII text, up to 4 characters |
| `vm3_dot` | Icon (`icon_24`) | `0x1218` |  | 844, 268, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm3_name` | String label (`label_35`) | `0x2230` |  | 851, 266, 45 × 12 | ASCII text, up to 12 characters |
| `vm3_bar` | Progress bar (`progress_59`) | `0x113B` |  | 898, 269, 28 × 4 | 0–100 |
| `vm3_cpu` | String label (`label_36`) | `0x2240` |  | 928, 265, 22 × 12 | ASCII text, up to 4 characters |
| `vm4_dot` | Icon (`icon_25`) | `0x1219` |  | 844, 281, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm4_name` | String label (`label_37`) | `0x2250` |  | 851, 278, 45 × 12 | ASCII text, up to 12 characters |
| `vm4_bar` | Progress bar (`progress_60`) | `0x113C` |  | 898, 282, 28 × 4 | 0–100 |
| `vm4_cpu` | String label (`label_38`) | `0x2260` |  | 928, 278, 22 × 12 | ASCII text, up to 4 characters |
| `vm5_dot` | Icon (`icon_26`) | `0x121A` |  | 844, 293, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm5_name` | String label (`label_39`) | `0x2270` |  | 851, 290, 45 × 12 | ASCII text, up to 12 characters |
| `vm5_bar` | Progress bar (`progress_61`) | `0x113D` |  | 898, 294, 28 × 4 | 0–100 |
| `vm5_cpu` | String label (`label_40`) | `0x2280` |  | 928, 290, 22 × 12 | ASCII text, up to 4 characters |
