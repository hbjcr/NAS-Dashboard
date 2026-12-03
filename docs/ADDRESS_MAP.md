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
- **Unused slots** (arrays/pools/VMs beyond what exists): blank the label (`00 00`), icon 4 (hidden), bar 0 — these bars carry their own track picture so an unused slot is empty.

## Status bar

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `sys_version` | String label (`label_0`) | `0x2000` |  | 18, 14, 94 × 13 | ASCII text, up to 16 characters |
| `sys_uptime` | String label (`label_1`) | `0x2010` |  | 96, 14, 83 × 13 | ASCII text, up to 14 characters |
| `rtc_date` | String label (`label_2`) | `0x2020` |  | 782, 14, 94 × 13 | ASCII text, up to 16 characters |
| `rtc_time` | String label (`label_3`) | `0x2030` |  | 890, 14, 52 × 13 | ASCII text, up to 8 characters |

## CPU

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `cpu_clock_int` | Image number (`pngNumber_0`) | `0x1000` |  | 91, 51, 4 × 8 | whole part |
| `cpu_clock_dec` | Image number (`pngNumber_1`) | `0x1001` |  | 97, 51, 4 × 8 | first decimal (0–9) |
| `cpu_total` | Image number (`pngNumber_2`) | `0x1002` |  | 19, 62, 39 × 20 |  |
| `cpu_bar` | Progress bar (`progress_0`) | `0x1100` |  | 18, 85, 97 × 6 | 0–100 |
| `core_C0_pct` | Text number (`number_0`) | `0x1003` | `0x1300` | 204, 68, 24 × 10 | 0–999, shown with "%"; colour via parameter address |
| `core_C1_pct` | Text number (`number_1`) | `0x1004` | `0x1310` | 204, 93, 24 × 10 | 0–999, shown with "%"; colour via parameter address |
| `core_C2_pct` | Text number (`number_2`) | `0x1005` | `0x1320` | 204, 119, 24 × 10 | 0–999, shown with "%"; colour via parameter address |
| `core_C3_pct` | Text number (`number_3`) | `0x1006` | `0x1330` | 204, 144, 24 × 10 | 0–999, shown with "%"; colour via parameter address |
| `cpu_hist` | Trend graph (`curve_0`) | `0xC001` |  | 18, 94, 96 × 54 | channel 1 — write points to 0xC001 (0–100 scale) |
| `core_C0_spark` | Trend graph (`curve_1`) | `0xC002` |  | 145, 64, 60 × 17 | channel 2 — write points to 0xC002 (0–100 scale) |
| `core_C1_spark` | Trend graph (`curve_2`) | `0xC003` |  | 145, 90, 60 × 17 | channel 3 — write points to 0xC003 (0–100 scale) |
| `core_C2_spark` | Trend graph (`curve_3`) | `0xC004` |  | 145, 115, 60 × 17 | channel 4 — write points to 0xC004 (0–100 scale) |
| `core_C3_spark` | Trend graph (`curve_4`) | `0xC005` |  | 145, 140, 60 × 17 | channel 5 — write points to 0xC005 (0–100 scale) |

## Memory

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `mem_used_int` | Image number (`pngNumber_3`) | `0x1007` |  | 409, 51, 8 × 8 | whole part |
| `mem_used_dec` | Image number (`pngNumber_4`) | `0x1008` |  | 419, 51, 4 × 8 | first decimal (0–9) |
| `mem_bar1` | Progress bar (`progress_1`) | `0x1101` |  | 257, 65, 208 × 17 | Apps+ZFS+Cached as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar2` | Progress bar (`progress_2`) | `0x1102` |  | 257, 65, 208 × 17 | Apps+ZFS as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_bar3` | Progress bar (`progress_3`) | `0x1103` |  | 257, 65, 208 × 17 | Apps as % of total (0–100), stacked: bar 1 at the bottom |
| `mem_apps_int` | Image number (`pngNumber_5`) | `0x1009` |  | 424, 92, 10 × 10 | whole part |
| `mem_apps_dec` | Image number (`pngNumber_6`) | `0x100A` |  | 436, 92, 5 × 10 | first decimal (0–9) |
| `mem_zfs_int` | Image number (`pngNumber_7`) | `0x100B` |  | 424, 109, 10 × 10 | whole part |
| `mem_zfs_dec` | Image number (`pngNumber_8`) | `0x100C` |  | 436, 109, 5 × 10 | first decimal (0–9) |
| `mem_cached_int` | Image number (`pngNumber_9`) | `0x100D` |  | 424, 127, 10 × 10 | whole part |
| `mem_cached_dec` | Image number (`pngNumber_10`) | `0x100E` |  | 436, 127, 5 × 10 | first decimal (0–9) |
| `mem_free_int` | Image number (`pngNumber_11`) | `0x100F` |  | 424, 144, 10 × 10 | whole part |
| `mem_free_dec` | Image number (`pngNumber_12`) | `0x1010` |  | 436, 144, 5 × 10 | first decimal (0–9) |

## Storage — disks

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `disk_D1` | Progress bar (`progress_4`) | `0x1104` |  | 518, 70, 18 × 66 | 0–100 |
| `disk_D2` | Progress bar (`progress_5`) | `0x1105` |  | 541, 70, 18 × 66 | 0–100 |
| `disk_D3` | Progress bar (`progress_6`) | `0x1106` |  | 564, 70, 18 × 66 | 0–100 |
| `disk_D4` | Progress bar (`progress_7`) | `0x1107` |  | 586, 70, 18 × 66 | 0–100 |
| `disk_D5` | Progress bar (`progress_8`) | `0x1108` |  | 609, 70, 18 × 66 | 0–100 |
| `disk_D6` | Progress bar (`progress_9`) | `0x1109` |  | 632, 70, 18 × 66 | 0–100 |
| `disk_D7` | Progress bar (`progress_10`) | `0x110A` |  | 654, 70, 18 × 66 | 0–100 |
| `disk_D8` | Progress bar (`progress_11`) | `0x110B` |  | 677, 70, 18 × 66 | 0–100 |
| `health_D1` | Icon (`icon_0`) | `0x1200` |  | 524, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D2` | Icon (`icon_1`) | `0x1201` |  | 547, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D3` | Icon (`icon_2`) | `0x1202` |  | 569, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D4` | Icon (`icon_3`) | `0x1203` |  | 592, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D5` | Icon (`icon_4`) | `0x1204` |  | 615, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D6` | Icon (`icon_5`) | `0x1205` |  | 638, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D7` | Icon (`icon_6`) | `0x1206` |  | 660, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `health_D8` | Icon (`icon_7`) | `0x1207` |  | 683, 152, 6 × 6 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |

## Storage — arrays

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `array1_dot` | Icon (`icon_8`) | `0x1208` |  | 713, 67, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array1_name` | String label (`label_4`) | `0x2040` |  | 720, 65, 40 × 8 | ASCII text, up to 12 characters |
| `array1_pct` | Image number (`pngNumber_13`) | `0x1011` |  | 799, 65, 12 × 8 |  |
| `array1_bar` | Progress bar (`progress_12`) | `0x110C` |  | 713, 74, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `array2_dot` | Icon (`icon_9`) | `0x1209` |  | 713, 85, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array2_name` | String label (`label_5`) | `0x2050` |  | 720, 83, 40 × 8 | ASCII text, up to 12 characters |
| `array2_pct` | Image number (`pngNumber_14`) | `0x1012` |  | 799, 83, 12 × 8 |  |
| `array2_bar` | Progress bar (`progress_13`) | `0x110D` |  | 713, 92, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `array3_dot` | Icon (`icon_10`) | `0x120A` |  | 713, 103, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array3_name` | String label (`label_6`) | `0x2060` |  | 720, 101, 40 × 8 | ASCII text, up to 12 characters |
| `array3_pct` | Image number (`pngNumber_15`) | `0x1013` |  | 799, 101, 12 × 8 |  |
| `array3_bar` | Progress bar (`progress_14`) | `0x110E` |  | 713, 110, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `array4_dot` | Icon (`icon_11`) | `0x120B` |  | 713, 121, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array4_name` | String label (`label_7`) | `0x2070` |  | 720, 119, 40 × 8 | ASCII text, up to 12 characters |
| `array4_pct` | Image number (`pngNumber_16`) | `0x1014` |  | 799, 119, 12 × 8 |  |
| `array4_bar` | Progress bar (`progress_15`) | `0x110F` |  | 713, 128, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `array5_dot` | Icon (`icon_12`) | `0x120C` |  | 713, 139, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `array5_name` | String label (`label_8`) | `0x2080` |  | 720, 137, 40 × 8 | ASCII text, up to 12 characters |
| `array5_pct` | Image number (`pngNumber_17`) | `0x1015` |  | 799, 137, 12 × 8 |  |
| `array5_bar` | Progress bar (`progress_16`) | `0x1110` |  | 713, 146, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |

## Storage — pools

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `pool1_dot` | Icon (`icon_13`) | `0x120D` |  | 836, 67, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool1_name` | String label (`label_9`) | `0x2090` |  | 843, 65, 40 × 8 | ASCII text, up to 12 characters |
| `pool1_pct` | Image number (`pngNumber_18`) | `0x1016` |  | 922, 65, 12 × 8 |  |
| `pool1_bar` | Progress bar (`progress_17`) | `0x1111` |  | 836, 74, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `pool2_dot` | Icon (`icon_14`) | `0x120E` |  | 836, 85, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool2_name` | String label (`label_10`) | `0x20A0` |  | 843, 83, 40 × 8 | ASCII text, up to 12 characters |
| `pool2_pct` | Image number (`pngNumber_19`) | `0x1017` |  | 922, 83, 12 × 8 |  |
| `pool2_bar` | Progress bar (`progress_18`) | `0x1112` |  | 836, 92, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `pool3_dot` | Icon (`icon_15`) | `0x120F` |  | 836, 103, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool3_name` | String label (`label_11`) | `0x20B0` |  | 843, 101, 40 × 8 | ASCII text, up to 12 characters |
| `pool3_pct` | Image number (`pngNumber_20`) | `0x1018` |  | 922, 101, 12 × 8 |  |
| `pool3_bar` | Progress bar (`progress_19`) | `0x1113` |  | 836, 110, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `pool4_dot` | Icon (`icon_16`) | `0x1210` |  | 836, 121, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool4_name` | String label (`label_12`) | `0x20C0` |  | 843, 119, 40 × 8 | ASCII text, up to 12 characters |
| `pool4_pct` | Image number (`pngNumber_21`) | `0x1019` |  | 922, 119, 12 × 8 |  |
| `pool4_bar` | Progress bar (`progress_20`) | `0x1114` |  | 836, 128, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `pool5_dot` | Icon (`icon_17`) | `0x1211` |  | 836, 139, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `pool5_name` | String label (`label_13`) | `0x20D0` |  | 843, 137, 40 × 8 | ASCII text, up to 12 characters |
| `pool5_pct` | Image number (`pngNumber_22`) | `0x101A` |  | 922, 137, 12 × 8 |  |
| `pool5_bar` | Progress bar (`progress_21`) | `0x1115` |  | 836, 146, 105 × 4 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |

## Network

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `net_down` | Image number (`pngNumber_23`) | `0x101B` |  | 28, 209, 32 × 12 |  |
| `net_up` | Image number (`pngNumber_24`) | `0x101C` |  | 73, 209, 32 × 12 |  |
| `port1_dot` | Icon (`icon_18`) | `0x1212` |  | 129, 206, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port1_name` | String label (`label_14`) | `0x20E0` |  | 136, 204, 20 × 8 | ASCII text, up to 6 characters |
| `port1_speed` | String label (`label_15`) | `0x20F0` |  | 153, 204, 13 × 7 | ASCII text, up to 4 characters |
| `port1_down` | Image number (`pngNumber_25`) | `0x101D` |  | 187, 204, 16 × 8 |  |
| `port1_up` | Image number (`pngNumber_26`) | `0x101E` |  | 211, 204, 16 × 8 |  |
| `port1_share` | Progress bar (`progress_22`) | `0x1116` |  | 129, 214, 98 × 4 | 0–100 |
| `port2_dot` | Icon (`icon_19`) | `0x1213` |  | 129, 223, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port2_name` | String label (`label_16`) | `0x2100` |  | 136, 221, 20 × 8 | ASCII text, up to 6 characters |
| `port2_speed` | String label (`label_17`) | `0x2110` |  | 153, 222, 13 × 7 | ASCII text, up to 4 characters |
| `port2_down` | Image number (`pngNumber_27`) | `0x101F` |  | 187, 221, 16 × 8 |  |
| `port2_up` | Image number (`pngNumber_28`) | `0x1020` |  | 211, 221, 16 × 8 |  |
| `port2_share` | Progress bar (`progress_23`) | `0x1117` |  | 129, 230, 98 × 4 | 0–100 |
| `port3_dot` | Icon (`icon_20`) | `0x1214` |  | 129, 240, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `port3_name` | String label (`label_18`) | `0x2120` |  | 136, 238, 20 × 8 | ASCII text, up to 6 characters |
| `port3_speed` | String label (`label_19`) | `0x2130` |  | 153, 238, 13 × 7 | ASCII text, up to 4 characters |
| `port3_down` | Image number (`pngNumber_29`) | `0x1021` |  | 187, 238, 16 × 8 |  |
| `port3_up` | Image number (`pngNumber_30`) | `0x1022` |  | 211, 238, 16 × 8 |  |
| `port3_share` | Progress bar (`progress_24`) | `0x1118` |  | 129, 248, 98 × 4 | 0–100 |
| `net_ip` | String label (`label_20`) | `0x2140` |  | 178, 262, 49 × 8 | ASCII text, up to 15 characters |
| `net_gw` | String label (`label_21`) | `0x2150` |  | 178, 272, 49 × 8 | ASCII text, up to 15 characters |
| `net_dns` | String label (`label_22`) | `0x2160` |  | 178, 284, 49 × 8 | ASCII text, up to 15 characters |
| `net_netbird` | String label (`label_23`) | `0x2170` |  | 178, 294, 49 × 8 | ASCII text, up to 15 characters |
| `net_hist_download` | Trend graph (`curve_5`) | `0xC006` |  | 20, 224, 97 × 63 | channel 6 — write points to 0xC006 (0–100 scale) |
| `net_hist_upload` | Trend graph (`curve_6`) | `0xC007` |  | 20, 224, 97 × 63 | channel 7 — write points to 0xC007 (0–100 scale) |

## Temps & fans

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `temp1` | Text number (`number_4`) | `0x1023` | `0x1340` | 285, 204, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp1_bar` | Progress bar (`progress_25`) | `0x1119` |  | 257, 214, 44 × 3 | 0–100 |
| `temp2` | Text number (`number_5`) | `0x1024` | `0x1350` | 336, 204, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp2_bar` | Progress bar (`progress_26`) | `0x111A` |  | 308, 214, 44 × 3 | 0–100 |
| `temp3` | Text number (`number_6`) | `0x1025` | `0x1360` | 285, 221, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp3_bar` | Progress bar (`progress_27`) | `0x111B` |  | 257, 230, 44 × 3 | 0–100 |
| `temp4` | Text number (`number_7`) | `0x1026` | `0x1370` | 336, 221, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp4_bar` | Progress bar (`progress_28`) | `0x111C` |  | 308, 230, 44 × 3 | 0–100 |
| `temp5` | Text number (`number_8`) | `0x1027` | `0x1380` | 285, 238, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp5_bar` | Progress bar (`progress_29`) | `0x111D` |  | 257, 248, 44 × 3 | 0–100 |
| `temp6` | Text number (`number_9`) | `0x1028` | `0x1390` | 336, 238, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp6_bar` | Progress bar (`progress_30`) | `0x111E` |  | 308, 248, 44 × 3 | 0–100 |
| `temp7` | Text number (`number_10`) | `0x1029` | `0x13A0` | 285, 255, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp7_bar` | Progress bar (`progress_31`) | `0x111F` |  | 257, 264, 44 × 3 | 0–100 |
| `temp8` | Text number (`number_11`) | `0x102A` | `0x13B0` | 336, 255, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp8_bar` | Progress bar (`progress_32`) | `0x1120` |  | 308, 264, 44 × 3 | 0–100 |
| `temp9` | Text number (`number_12`) | `0x102B` | `0x13C0` | 285, 272, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp9_bar` | Progress bar (`progress_33`) | `0x1121` |  | 257, 282, 44 × 3 | 0–100 |
| `temp10` | Text number (`number_13`) | `0x102C` | `0x13D0` | 336, 272, 16 × 8 | 0–999, shown with "°"; colour via parameter address |
| `temp10_bar` | Progress bar (`progress_34`) | `0x1122` |  | 308, 282, 44 × 3 | 0–100 |
| `fan1_bar` | Progress bar (`progress_35`) | `0x1123` |  | 391, 208, 50 × 3 | 0–100 |
| `fan1` | Image number (`pngNumber_31`) | `0x102D` |  | 449, 205, 16 × 8 |  |
| `fan2_bar` | Progress bar (`progress_36`) | `0x1124` |  | 391, 220, 50 × 3 | 0–100 |
| `fan2` | Image number (`pngNumber_32`) | `0x102E` |  | 449, 218, 16 × 8 |  |
| `fan3_bar` | Progress bar (`progress_37`) | `0x1125` |  | 391, 234, 50 × 3 | 0–100 |
| `fan3` | Image number (`pngNumber_33`) | `0x102F` |  | 449, 231, 16 × 8 |  |
| `fan4_bar` | Progress bar (`progress_38`) | `0x1126` |  | 391, 246, 50 × 3 | 0–100 |
| `fan4` | Image number (`pngNumber_34`) | `0x1030` |  | 449, 244, 16 × 8 |  |
| `fan5_bar` | Progress bar (`progress_39`) | `0x1127` |  | 391, 260, 50 × 3 | 0–100 |
| `fan5` | Image number (`pngNumber_35`) | `0x1031` |  | 449, 257, 16 × 8 |  |
| `fan6_bar` | Progress bar (`progress_40`) | `0x1128` |  | 391, 272, 50 × 3 | 0–100 |
| `fan6` | Image number (`pngNumber_36`) | `0x1032` |  | 449, 270, 16 × 8 |  |
| `fan7_bar` | Progress bar (`progress_41`) | `0x1129` |  | 391, 286, 50 × 3 | 0–100 |
| `fan7` | Image number (`pngNumber_37`) | `0x1033` |  | 449, 283, 16 × 8 |  |

## Power

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `power_total` | Image number (`pngNumber_38`) | `0x1034` |  | 482, 202, 52 × 24 |  |
| `ups_dot` | Icon (`icon_21`) | `0x1215` |  | 495, 276, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `ups_state` | String label (`label_24`) | `0x2180` |  | 518, 274, 35 × 7 | ASCII text, up to 11 characters |
| `ups_batt` | Image number (`pngNumber_39`) | `0x1035` |  | 571, 274, 12 × 8 |  |
| `ups_bar` | Progress bar (`progress_42`) | `0x112A` |  | 495, 284, 95 × 4 | 0–100 |
| `ups_runtime` | Image number (`pngNumber_40`) | `0x1036` |  | 566, 290, 12 × 8 |  |
| `part1_bar` | Progress bar (`progress_43`) | `0x112B` |  | 643, 207, 40 × 3 | 0–100 |
| `part1` | Image number (`pngNumber_41`) | `0x1037` |  | 691, 204, 12 × 8 |  |
| `part2_bar` | Progress bar (`progress_44`) | `0x112C` |  | 643, 218, 40 × 3 | 0–100 |
| `part2` | Image number (`pngNumber_42`) | `0x1038` |  | 691, 215, 12 × 8 |  |
| `part3_bar` | Progress bar (`progress_45`) | `0x112D` |  | 643, 228, 40 × 3 | 0–100 |
| `part3` | Image number (`pngNumber_43`) | `0x1039` |  | 691, 226, 12 × 8 |  |
| `part4_bar` | Progress bar (`progress_46`) | `0x112E` |  | 643, 238, 40 × 3 | 0–100 |
| `part4` | Image number (`pngNumber_44`) | `0x103A` |  | 691, 236, 12 × 8 |  |
| `part5_bar` | Progress bar (`progress_47`) | `0x112F` |  | 643, 249, 40 × 3 | 0–100 |
| `part5` | Image number (`pngNumber_45`) | `0x103B` |  | 691, 246, 12 × 8 |  |
| `part6_bar` | Progress bar (`progress_48`) | `0x1130` |  | 643, 260, 40 × 3 | 0–100 |
| `part6` | Image number (`pngNumber_46`) | `0x103C` |  | 691, 257, 12 × 8 |  |
| `part7_bar` | Progress bar (`progress_49`) | `0x1131` |  | 643, 270, 40 × 3 | 0–100 |
| `part7` | Image number (`pngNumber_47`) | `0x103D` |  | 691, 268, 12 × 8 |  |
| `part8_bar` | Progress bar (`progress_50`) | `0x1132` |  | 643, 280, 40 × 3 | 0–100 |
| `part8` | Image number (`pngNumber_48`) | `0x103E` |  | 691, 278, 12 × 8 |  |
| `part9_bar` | Progress bar (`progress_51`) | `0x1133` |  | 643, 291, 40 × 3 | 0–100 |
| `part9` | Image number (`pngNumber_49`) | `0x103F` |  | 691, 288, 12 × 8 |  |
| `power_hist` | Trend graph (`curve_7`) | `0xC008` |  | 496, 228, 94 × 29 | channel 8 — write points to 0xC008 (0–100 scale) |

## Compute — Docker

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `docker_updates` | String label (`label_25`) | `0x2190` |  | 796, 190, 32 × 8 | ASCII text, up to 10 characters |
| `docker_run` | Image number (`pngNumber_50`) | `0x1040` |  | 733, 204, 22 × 17 |  |
| `docker_total` | Image number (`pngNumber_51`) | `0x1041` |  | 759, 211, 12 × 9 |  |
| `docker_ram_int` | Image number (`pngNumber_52`) | `0x1042` |  | 791, 213, 8 × 7 | whole part |
| `docker_ram_dec` | Image number (`pngNumber_53`) | `0x1043` |  | 801, 213, 4 × 7 | first decimal (0–9) |
| `ctr1_name` | String label (`label_26`) | `0x21A0` |  | 733, 236, 37 × 8 | ASCII text, up to 12 characters |
| `ctr1_bar` | Progress bar (`progress_52`) | `0x1134` |  | 774, 238, 35 × 3 | 0–100 |
| `ctr1_cpu` | Image number (`pngNumber_54`) | `0x1044` |  | 809, 236, 12 × 8 |  |
| `ctr2_name` | String label (`label_27`) | `0x21B0` |  | 733, 247, 37 × 8 | ASCII text, up to 12 characters |
| `ctr2_bar` | Progress bar (`progress_53`) | `0x1135` |  | 774, 249, 35 × 3 | 0–100 |
| `ctr2_cpu` | Image number (`pngNumber_55`) | `0x1045` |  | 809, 246, 12 × 8 |  |
| `ctr3_name` | String label (`label_28`) | `0x21C0` |  | 733, 258, 37 × 8 | ASCII text, up to 12 characters |
| `ctr3_bar` | Progress bar (`progress_54`) | `0x1136` |  | 774, 260, 35 × 3 | 0–100 |
| `ctr3_cpu` | Image number (`pngNumber_56`) | `0x1046` |  | 809, 258, 12 × 8 |  |
| `ctr4_name` | String label (`label_29`) | `0x21D0` |  | 733, 269, 37 × 8 | ASCII text, up to 12 characters |
| `ctr4_bar` | Progress bar (`progress_55`) | `0x1137` |  | 774, 271, 35 × 3 | 0–100 |
| `ctr4_cpu` | Image number (`pngNumber_57`) | `0x1047` |  | 809, 268, 12 × 8 |  |
| `ctr5_name` | String label (`label_30`) | `0x21E0` |  | 733, 280, 37 × 8 | ASCII text, up to 12 characters |
| `ctr5_bar` | Progress bar (`progress_56`) | `0x1138` |  | 774, 282, 35 × 3 | 0–100 |
| `ctr5_cpu` | Image number (`pngNumber_58`) | `0x1048` |  | 809, 280, 12 × 8 |  |

## Compute — VMs

| Value | Widget | Address | Param | x, y, w × h | Notes |
|---|---|---|---|---|---|
| `vm_run` | Image number (`pngNumber_59`) | `0x1049` |  | 846, 204, 11 × 17 |  |
| `vm_total` | Image number (`pngNumber_60`) | `0x104A` |  | 861, 211, 6 × 9 |  |
| `vm_ram` | Image number (`pngNumber_61`) | `0x104B` |  | 895, 213, 8 × 7 |  |
| `vm1_dot` | Icon (`icon_22`) | `0x1216` |  | 846, 238, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm1_name` | String label (`label_31`) | `0x21F0` |  | 852, 236, 31 × 8 | ASCII text, up to 12 characters |
| `vm1_bar` | Progress bar (`progress_57`) | `0x1139` |  | 887, 238, 35 × 3 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `vm1_cpu` | String label (`label_32`) | `0x2200` |  | 926, 236, 15 × 8 | ASCII text, up to 4 characters |
| `vm2_dot` | Icon (`icon_23`) | `0x1217` |  | 846, 248, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm2_name` | String label (`label_33`) | `0x2210` |  | 852, 247, 31 × 8 | ASCII text, up to 12 characters |
| `vm2_bar` | Progress bar (`progress_58`) | `0x113A` |  | 887, 249, 35 × 3 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `vm2_cpu` | String label (`label_34`) | `0x2220` |  | 926, 246, 15 × 8 | ASCII text, up to 4 characters |
| `vm3_dot` | Icon (`icon_24`) | `0x1218` |  | 846, 260, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm3_name` | String label (`label_35`) | `0x2230` |  | 852, 258, 31 × 8 | ASCII text, up to 12 characters |
| `vm3_bar` | Progress bar (`progress_59`) | `0x113B` |  | 887, 260, 35 × 3 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `vm3_cpu` | String label (`label_36`) | `0x2240` |  | 926, 258, 15 × 8 | ASCII text, up to 4 characters |
| `vm4_dot` | Icon (`icon_25`) | `0x1219` |  | 846, 270, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm4_name` | String label (`label_37`) | `0x2250` |  | 852, 269, 31 × 8 | ASCII text, up to 12 characters |
| `vm4_bar` | Progress bar (`progress_60`) | `0x113C` |  | 887, 271, 35 × 3 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `vm4_cpu` | String label (`label_38`) | `0x2260` |  | 926, 268, 15 × 8 | ASCII text, up to 4 characters |
| `vm5_dot` | Icon (`icon_26`) | `0x121A` |  | 846, 282, 4 × 4 | 0 hollow ring (empty/stopped/down/no data) · 1 green OK · 2 amber busy/warning · 3 red failed · 4 hidden |
| `vm5_name` | String label (`label_39`) | `0x2270` |  | 852, 280, 31 × 8 | ASCII text, up to 12 characters |
| `vm5_bar` | Progress bar (`progress_61`) | `0x113D` |  | 887, 282, 35 × 3 | 0–100 (bar has its own track: hide the slot by moving it off-screen) |
| `vm5_cpu` | String label (`label_40`) | `0x2280` |  | 926, 280, 15 × 8 | ASCII text, up to 4 characters |
