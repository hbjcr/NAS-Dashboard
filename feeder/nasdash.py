#!/usr/bin/env python3
"""NAS Dashboard feeder: reads live stats and sends them to the 960x320 UART screen.

Real data on Unraid/Linux (standard library only) and on Windows (psutil, plus LibreHardwareMonitor for
temperatures and CPU watts); simulated data anywhere with --demo.

  python3 nasdash.py --port /dev/ttyUSB0            # Unraid, real stats
  py -3 nasdash.py --port COM3 --demo               # Windows test with fake data
  py -3 nasdash.py --port COM3 --demo --debug       # ... and print every frame sent / byte received
  py -3 nasdash.py --list-ports                     # which serial ports exist
  (on Windows use "py -3", not "py": plain "py" follows the #! line above and may pick another Python)
  python3 nasdash.py --dry-run --demo --once        # print frames, no screen needed
  setup-windows.bat / setup-unraid.sh               # one-step setup: installs, detects, starts automatically

Linux (Unraid) needs nothing beyond Python 3: the serial port is driven with termios.
Windows needs pyserial and psutil (py -3 -m pip install -r requirements.txt).
Frame format: 5A A5 | len | 10 | addr(2) | data | CRC-16/Modbus (low byte first).
"""
import argparse, collections, fnmatch, glob, json, math, os, random, re, subprocess, sys, time, traceback, urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))


def log(msg):
    print(f'{datetime.now():%Y-%m-%d %H:%M:%S} {msg}', flush=True)


# ---------------------------------------------------------------- serial port
class PosixSerial:
    """Raw 8N1 serial port with the standard library only (Linux/Unraid: no pyserial to reinstall after reboots)."""

    def __init__(self, port, baud):
        import termios
        rate = getattr(termios, f'B{baud}', None)
        if rate is None:
            raise ValueError(f'unsupported baud rate {baud}')
        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attr = termios.tcgetattr(self.fd)
        attr[0] = 0                                                         # iflag: raw input
        attr[1] = 0                                                         # oflag: raw output
        attr[2] = termios.CS8 | termios.CREAD | termios.CLOCAL              # cflag: 8 data bits, no parity, 1 stop
        attr[3] = 0                                                         # lflag: no echo, no line editing
        attr[4] = attr[5] = rate
        attr[6][termios.VMIN] = 0
        attr[6][termios.VTIME] = 0
        termios.tcsetattr(self.fd, termios.TCSANOW, attr)
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def write(self, data):
        view = memoryview(data)
        deadline = time.time() + 2
        while view:
            try:
                n = os.write(self.fd, view)
                view = view[n:]
            except BlockingIOError:
                if time.time() > deadline:
                    raise OSError('serial write timed out')
                time.sleep(0.005)

    def read(self, n):
        try:
            return os.read(self.fd, n)
        except BlockingIOError:
            return b''

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass


def open_serial(port, baud):
    if os.name == 'posix':
        return PosixSerial(port, baud)
    import serial  # pyserial (Windows); checked in main()
    return serial.Serial(port, baud, timeout=0, write_timeout=2)


def list_ports():
    if os.name == 'posix':
        found = sorted(glob.glob('/dev/serial/by-id/*')) or sorted(glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*'))
        for p in found:
            print(f'{p}  ->  {os.path.realpath(p)}')
    else:
        try:
            from serial.tools import list_ports as lp
        except ImportError:
            print(f'pyserial is not installed for {sys.executable}: "{sys.executable}" -m pip install pyserial')
            return
        found = list(lp.comports())
        for p in found:
            print(f'{p.device:8} {p.description}')
    if not found:
        print('no serial ports found - is the USB-serial adapter plugged in?')


# ---------------------------------------------------------------- protocol
def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def frame(addr, payload):
    body = bytes([0x10]) + addr.to_bytes(2, 'big') + payload
    c = crc16(body)
    return b'\x5A\xA5' + bytes([len(body) + 2]) + body + bytes([c & 0xFF, c >> 8])


class Screen:
    """Sends values by widget id (see addresses.json); skips values that did not change."""

    def __init__(self, port, baud, dry_run, addresses, curve_scale, debug=False):
        self.addr = addresses
        self.dry = dry_run
        self.debug = debug
        self.port, self.baud = port, baud
        self.cache = {}
        self.curve_scale = curve_scale
        self.hist = {k: collections.deque(maxlen=v['w']) for k, v in addresses.items() if v['type'] == 'curve'}
        self.ser = None
        self.next_try = 0

    def connected(self):
        """Opens the port if needed (retrying every 5 s); True when frames can be sent."""
        if self.dry or self.ser is not None:
            return True
        if time.time() < self.next_try:
            return False
        port = self.port
        if port == 'auto':
            found = serial_candidates()
            if not found:
                self.next_try = time.time() + 5
                if not getattr(self, 'warned', False):
                    log('no USB serial port found - is the screen plugged in? Retrying every 5 s')
                    self.warned = True
                return False
            port = found[0][0]
            if len(found) > 1 and not getattr(self, 'warned_multi', False):
                log('several USB serial ports: ' + ', '.join(p for p, _ in found) + f' - using {port} '
                    '(set "port" in config.json to choose)')
                self.warned_multi = True
        try:
            self.ser = open_serial(port, self.baud)
            log(f'connected to {port} at {self.baud} baud')
            return True
        except Exception as e:
            self.next_try = time.time() + 5
            if not getattr(self, 'warned', False):
                log(f'cannot open {port}: {e} - retrying every 5 s')
                self.warned = True
            return False

    def _drop(self, err):
        log(f'serial port lost ({err}) - reconnecting')
        try:
            self.ser.close()
        except Exception:
            pass
        self.ser = None
        self.warned = False
        self.next_try = time.time() + 2

    def _send(self, addr, payload, label=''):
        f = frame(addr, payload)
        if self.dry:
            print(f'{label:>18}  {f.hex(" ").upper()}')
            return
        if self.ser is None:
            return
        try:
            self.ser.write(f)
        except Exception as e:  # unplugged adapter, screen power loss on some adapters
            self._drop(e)
            return
        if self.debug:
            log(f'-> {label:>18}  {f.hex(" ").upper()}')
        time.sleep(0.002)  # give the screen a moment between frames

    def word(self, wid, value):
        """Image number / text number / progress bar / icon: one 16-bit word."""
        if wid not in self.addr:
            return
        v = int(max(0, min(65535, round(value))))
        if self.cache.get(wid) == v:
            return
        self.cache[wid] = v
        self._send(int(self.addr[wid]['address'], 16), v.to_bytes(2, 'big'), wid)

    def decimal(self, base, value):
        """Values shown as whole part + one decimal (two image numbers, dot in the background)."""
        tenths = int(round(max(0, value) * 10))
        self.word(base + '_int', tenths // 10)
        self.word(base + '_dec', tenths % 10)

    def text(self, wid, s, max_chars):
        if wid not in self.addr:
            return
        s = s.encode('ascii', 'replace')[:max_chars]
        if self.cache.get(wid) == s:
            return
        self.cache[wid] = s
        self._send(int(self.addr[wid]['address'], 16), s + b'\x00\x00', wid)

    def curve_point(self, wid, percent):
        """Append one point (0–100 %) to a trend graph and remember it for resends."""
        if wid not in self.hist:
            return
        v = self._scale(wid, percent)
        self.hist[wid].append(v)
        self._send(int(self.addr[wid]['address'], 16), v.to_bytes(2, 'big'), wid)

    def _scale(self, wid, percent):
        top = self.addr[wid]['h'] - 1 if self.curve_scale == 'height' else float(self.curve_scale)
        return int(max(0, min(top, round(percent / 100 * top))))

    def resend_curves(self):
        """The screen clears trend graphs on every page change: send the stored history again."""
        for wid, pts in self.hist.items():
            pts = list(pts)
            for i in range(0, len(pts), 100):  # stay well under the 255-byte frame limit
                chunk = b''.join(p.to_bytes(2, 'big') for p in pts[i:i + 100])
                if chunk:
                    self._send(int(self.addr[wid]['address'], 16), chunk, wid + ' (history)')

    def resend_all(self):
        cached = dict(self.cache)
        self.cache.clear()
        for wid, v in cached.items():
            if isinstance(v, bytes):
                self.cache[wid] = v
                self._send(int(self.addr[wid]['address'], 16), v + b'\x00\x00', wid)
            else:
                self.word(wid, v)
        self.resend_curves()

    def set_page(self, page):
        self._send(0x7000, page.to_bytes(2, 'big'), 'switch page')

    def incoming(self):
        """True when the screen sent something (e.g. the Light/Dark button was tapped)."""
        if self.ser is None:
            return False
        try:
            data = self.ser.read(256)
        except Exception as e:
            self._drop(e)
            return False
        if data and self.debug:
            log(f'<- received  {data.hex(" ").upper()}')
        return bool(data)


# ---------------------------------------------------------------- helpers


def host_path(path):
    """Use mounted host filesystems in Docker, otherwise native Linux paths."""
    host = '/host' + path
    if os.path.exists('/host/proc') and (os.path.exists(host) or path.startswith(('/proc/', '/sys/'))):
        return host
    return path

def read(path, default=''):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return ''


def level_icon(v, warn, crit):
    return 3 if v >= crit else 2 if v >= warn else 1


def fmt_uptime(sec):
    d, rem = divmod(int(sec), 86400)
    h, rem = divmod(rem, 3600)
    return f'up {d}d {h}h' if d else f'up {h}h {rem // 60}m'


def fmt_speed(mbps):
    """Link speed in at most 4 characters: 100M, 866M, 1G, 2.5G, 10G. Unknown -> ''."""
    # Windows reports an unknown speed as 2^32-1 bit/s (4294 Mb/s); its loopback says 2^30 (1073 Mb/s)
    if mbps <= 0 or int(mbps) in (4294, 1073):
        return ''
    if mbps < 1000:
        return f'{int(mbps)}M'
    g = mbps / 1000
    return (f'{g:.1f}'.rstrip('0').rstrip('.') if g < 10 else f'{g:.0f}') + 'G'


# ---------------------------------------------------------------- settings and auto-detection
# Every setting has a default; config.json only needs what you want to change. "auto" = detect it.
DEFAULTS = {
    'port': 'auto', 'baud': 115200,
    'interval_s': 2, 'slow_interval_s': 10, 'full_refresh_s': 60,
    'curve_scale': 'height', 'net_graph_max_mbps': 1000, 'power_graph_max_w': 200, 'power_graph_point_s': 26,
    'bays': 'auto', 'ports': 'auto', 'netbird_if': 'auto', 'temps': 'auto',
    'public_ip_url': 'https://api.ipify.org', 'public_ip_refresh_s': 900,
    'ups_host': '127.0.0.1', 'ups_port': 3551, 'ups_nominal_w': 0, 'ups_from_battery': True,
    'lhm_url': 'http://127.0.0.1:8085/data.json',
    'lhm_cpu_power': ['*/powers/cpu package', '*/powers/package'],
    'lhm_cpu_clock': ['*/clocks/core #*', '*/clocks/p-core #*'],
    'power_estimates': {'drive_active_w': 4.0, 'drive_standby_w': 0.5, 'other_w': 40},
}

# Screen slots: CPU, Chipset, Board, 10GbE, RAM, HBA, HDD max -> warn/crit thresholds
TEMP_LIMITS = [(80, 95), (80, 95), (60, 75), (85, 100), (70, 85), (85, 100), (45, 55)]
# "temps": "auto" on Linux: alternatives per slot, from `sensors -j` (chip and feature globs; the hottest match wins)
AUTO_TEMPS_LINUX = [
    {'any': [{'chip': 'coretemp-*', 'feature': 'Package id *'}, {'chip': ['k10temp-*', 'zenpower-*'], 'feature': ['Tctl', 'Tdie']}]},
    {'chip': 'pch_*'},
    {'any': [{'chip': ['nct*', 'it87*', 'w83*', 'f71*'], 'feature': ['SYSTIN', 'Motherboard', 'System*']}, {'chip': 'acpitz-*'}]},
    {'chip': ['ixgbe-*', 'i40e-*', 'ice-*', 'mlx*', 'atlantic-*', 'aqc*', 'bnxt*', 'tg3-*', 'r8169*', 'r8125*', 'r8126*']},
    {'chip': ['spd5118-*', 'jc42-*']},
    {},  # HBA: LSI/Broadcom HBAs (mpt3sas) expose no temperature sensor to Linux
    {'source': 'hdd_max'},
]
# ... on Windows: LibreHardwareMonitor sensor paths or ids
AUTO_TEMPS_WINDOWS = [
    {'lhm': ['*/temperatures/cpu package', '*/temperatures/core (tctl/tdie)', '*/temperatures/core max']},
    {'lhm': ['*/temperatures/pch*', '*/temperatures/chipset*']},
    {'lhm': ['*/temperatures/system*', '*/temperatures/motherboard*']},
    {},  # 10GbE: Windows network adapters don't report temperatures
    {'lhm': ['*/temperatures/dimm*', '*memory*/temperatures/*']},
    {},  # HBA
    {'any': [{'source': 'hdd_max'}, {'lhm': ['/hdd/*/temperature/*', '/nvme/*/temperature/*', '/ssd/*/temperature/*']}]},
]
USB_SERIAL_IDS = {0x1A86: 'CH340/CH9102', 0x10C4: 'CP210x', 0x0403: 'FTDI', 0x067B: 'PL2303'}
VIRTUAL_ADAPTER = re.compile(r'loopback|bluetooth|vethernet|virtual|vmware|vbox|hyper-v|wsl|tailscale|zerotier|wireguard|'
                             r'netbird|^wt\d|tap|tun|npcap|teredo|isatap|docker|^veth|^br-|^virbr|^lo$', re.I)


def load_config(path):
    cfg = json.loads(json.dumps(DEFAULTS))
    if path and os.path.exists(path):
        user = json.load(open(path, encoding='utf-8'))
        cfg.update({k: v for k, v in user.items() if not k.startswith('_')})
    return cfg


def serial_candidates():
    """USB serial ports, most likely screen adapter first: [(port, description)]."""
    found = []
    if os.name == 'posix':
        for p in sorted(glob.glob('/dev/serial/by-id/*')):
            found.append((p, os.path.basename(p)))
        if not found:
            found = [(p, '') for p in sorted(glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*'))]
        rank = lambda c: 0 if re.search(r'1a86|10c4|0403|067b|ch34|cp210|ftdi|pl2303|usb.?serial', c[1], re.I) else 1
    else:
        try:
            from serial.tools import list_ports as lp
        except ImportError:
            return []
        for p in lp.comports():
            if p.vid is not None:  # USB only (skips built-in COM1 and Bluetooth ports)
                found.append((p.device, f'{p.description} [{USB_SERIAL_IDS.get(p.vid, "%04X:%04X" % (p.vid, p.pid or 0))}]'))
        rank = lambda c: 0 if any(n in c[1] for n in USB_SERIAL_IDS.values()) else 1
    return sorted(found, key=rank)


def netbird_ip(addrs_by_if, name):
    """The NetBird address: the configured interface, or any address in NetBird's 100.64.0.0/10 range."""
    import ipaddress
    if name and name != 'auto' and addrs_by_if.get(name):
        return addrs_by_if[name][0]
    for ifname, addrs in addrs_by_if.items():
        for a in addrs:
            try:
                if ipaddress.ip_address(a) in ipaddress.ip_network('100.64.0.0/10'):
                    return a
            except ValueError:
                pass
    return '-'


def linux_temp(data, spec):
    """Hottest `temp*_input` in `sensors -j` output whose chip and feature match the spec's globs."""
    chips = spec.get('chip') or []
    feats = spec.get('feature') or ['*']
    chips, feats = ([chips] if isinstance(chips, str) else chips), ([feats] if isinstance(feats, str) else feats)
    vals = []
    for chip, features in data.items():
        if not any(fnmatch.fnmatch(chip, c) for c in chips):
            continue
        for feat, readings in features.items():
            if isinstance(readings, dict) and any(fnmatch.fnmatch(feat, f) for f in feats):
                vals += [v for k, v in readings.items() if k.startswith('temp') and k.endswith('_input') and 0 < v < 150]
    return max(vals) if vals else None


def temp_specs(cfg, auto):
    specs = auto if cfg.get('temps') == 'auto' else cfg.get('temps', [])
    out = []
    for i, s in enumerate(specs):
        warn, crit = TEMP_LIMITS[i] if i < len(TEMP_LIMITS) else (80, 95)
        out.append(dict({'warn': warn, 'crit': crit}, **s))
    return out


def port_entries(cfg):
    """`ports` entries are an interface name, or {"name": <interface>, "label": <text on screen, max 6 chars>}."""
    out = []
    for p in cfg.get('ports', []):
        if isinstance(p, dict):
            out.append((p.get('name', ''), p.get('label') or p.get('name', '')))
        else:
            out.append((p, p))
    return out


def parse_kv(text):
    """'KEY  : value' lines (apcupsd status) -> dict."""
    out = {}
    for line in text.splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            out[k.strip()] = v.strip()
    return out


def num(text, default=0.0):
    """First number in a string, in either notation: '4300.0 MHz', '4300,0 MHz', '4,300.0', '4.300,0'."""
    m = re.search(r'-?\d[\d.,]*', str(text or ''))
    if not m:
        return default
    t = m[0].rstrip('.,')
    if '.' in t and ',' in t:  # both: the last one is the decimal mark
        dec = '.' if t.rfind('.') > t.rfind(',') else ','
        t = t.replace(',' if dec == '.' else '.', '').replace(',', '.')
    elif t.count(',') == 1:
        t = t.replace(',', '.')
    elif t.count(',') > 1 or t.count('.') > 1:  # only thousands separators
        t = t.replace(',', '').replace('.', '')
    try:
        return float(t)
    except ValueError:
        return default


def apc_nis(host, port, timeout=2):
    """apcupsd's network information server (what apcaccess uses): works on Linux and Windows alike."""
    import socket

    def recv(s, n):
        buf = b''
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise OSError('apcupsd closed the connection')
            buf += chunk
        return buf

    with socket.create_connection((host, port), timeout) as s:
        s.sendall(b'\x00\x06status')
        lines = []
        while True:
            n = int.from_bytes(recv(s, 2), 'big')
            if n == 0:
                break
            lines.append(recv(s, n).decode('ascii', 'replace'))
    return parse_kv(''.join(lines))


def lan_ip():
    """The address of the interface that holds the default route (no packet is sent)."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1', 9))
            return s.getsockname()[0]
    except OSError:
        return '-'


class Source:
    """What the real data sources share: public IP, UPS, and splitting the power total."""

    def __init__(self, cfg):
        self.cfg = cfg

    def public_ip(self):
        """Asks an outside service (public_ip_url) for the address the internet sees; at most every 15 min."""
        now = time.time()
        if now - getattr(self, 'pub_at', 0) >= self.cfg.get('public_ip_refresh_s', 900):
            self.pub_at = now
            try:
                with urllib.request.urlopen(self.cfg.get('public_ip_url', 'https://api.ipify.org'), timeout=3) as r:
                    ip = r.read(64).decode().strip()
                if re.fullmatch(r'\d{1,3}(\.\d{1,3}){3}', ip):
                    self.pub = ip
            except Exception:
                self.pub_at = now - self.cfg.get('public_ip_refresh_s', 900) + 60  # offline: retry in a minute
        return getattr(self, 'pub', '-')

    def port_list(self):
        """[(interface, label)] from config, or detected ("auto"; re-checked every minute)."""
        if self.cfg.get('ports') != 'auto':
            return port_entries(self.cfg)
        if time.time() - getattr(self, 'ports_at', 0) > 60 or not getattr(self, 'ports_auto', None):
            self.ports_at, self.ports_auto = time.time(), self.detect_ports()
        return self.ports_auto

    def temps(self, bays):
        return [{'v': self.temp_value(spec, bays), 'warn': spec['warn'], 'crit': spec['crit']}
                for spec in temp_specs(self.cfg, self.AUTO_TEMPS)]

    def temp_value(self, spec, bays):
        if 'any' in spec:  # alternatives: the first one that has a reading
            for alt in spec['any']:
                v = self.temp_value(alt, bays)
                if v is not None:
                    return v
            return None
        if spec.get('source') == 'hdd_max':
            t = [b['temp'] for b in bays if b and b.get('temp') is not None]
            return max(t) if t else None
        return self.sensor_value(spec)

    def ups_raw(self):
        """apcupsd status as a dict, or {} without apcupsd."""
        try:
            return apc_nis(self.cfg.get('ups_host', '127.0.0.1'), int(self.cfg.get('ups_port', 3551)))
        except (OSError, ValueError):
            return {}

    def ups(self):
        """{'state', 'icon', 'batt', 'runtime', 'watts'} or None. watts = measured whole-system load, if known."""
        u = self.ups_raw()
        if not u:
            return None
        status = u.get('STATUS', '')
        watts = None
        nom = num(u.get('NOMPOWER')) or float(self.cfg.get('ups_nominal_w', 0) or 0)
        if u.get('LOADPCT') and nom:
            watts = num(u['LOADPCT']) / 100 * nom
        return {'state': 'on line' if 'ONLINE' in status else 'on battery' if 'ONBATT' in status else status.lower()[:11],
                'icon': 1 if 'ONLINE' in status else 3 if 'LOWBATT' in status else 2,
                'batt': num(u.get('BCHARGE')), 'runtime': num(u.get('TIMELEFT')), 'watts': watts}

    def split_power(self, cpu_w, bays, ups):
        """CPU (measured), drives (spinning/standby count x configured watts), other = whole system - both."""
        est = self.cfg.get('power_estimates', {})
        drives = sum(est.get('drive_standby_w', 0.5) if b.get('spundown') else est.get('drive_active_w', 4.0)
                     for b in bays if b)
        total = ups['watts'] if ups and ups.get('watts') is not None else None
        if total is None:  # nothing measures the whole system: use the configured guess for the rest
            total = cpu_w + drives + est.get('other_w', 40)
        return {'total': total, 'parts': [cpu_w, drives, max(0, total - cpu_w - drives)], 'ups': ups}


# ---------------------------------------------------------------- real data: Unraid / Linux
class Unraid(Source):
    """Linux, standard library only: /proc, /sys, Unraid's disks.ini, `sensors -j`, apcupsd."""
    AUTO_TEMPS = AUTO_TEMPS_LINUX

    def __init__(self, cfg):
        super().__init__(cfg)
        self.prev_cpu = None
        self.prev_net = None
        self.prev_rapl = None
        self.cores = self._core_map()

    def _core_map(self):
        """Group logical CPUs by physical core -> [[cpu ids of C0], [C1], ...]."""
        cores = collections.defaultdict(list)
        for p in glob.glob(host_path('/sys/devices/system/cpu/cpu[0-9]*/topology/core_id')):
            cpu = int(re.search(r'cpu(\d+)/', p)[1])
            cores[int(read(p, '0'))].append(cpu)
        return [sorted(v) for _, v in sorted(cores.items())]

    def cpu(self):
        rows = {}
        for line in read(host_path('/proc/stat')).splitlines():
            if line.startswith('cpu'):
                p = line.split()
                vals = list(map(int, p[1:]))
                idle = vals[3] + vals[4]
                rows[p[0]] = (sum(vals), idle)
        out = {'total': 0, 'cores': [0] * max(1, len(self.cores))}
        if self.prev_cpu:
            def busy(k):
                t0, i0 = self.prev_cpu.get(k, (0, 0))
                t1, i1 = rows.get(k, (0, 0))
                return 100 * (1 - (i1 - i0) / (t1 - t0)) if t1 > t0 else 0
            out['total'] = busy('cpu')
            out['cores'] = [sum(busy(f'cpu{c}') for c in grp) / len(grp) for grp in self.cores]
        self.prev_cpu = rows
        mhz = [float(m) for m in re.findall(r'cpu MHz\s*:\s*([\d.]+)', read(host_path('/proc/cpuinfo')))]
        out['ghz'] = (sum(mhz) / len(mhz) / 1000) if mhz else 0
        return out

    def memory(self):
        m = {k: int(v) * 1024 for k, v in re.findall(r'^(\w+):\s+(\d+)', read(host_path('/proc/meminfo')), re.M)}
        arc = re.search(r'^size\s+\d+\s+(\d+)', read(host_path('/proc/spl/kstat/zfs/arcstats')), re.M)
        arc = int(arc[1]) if arc else 0
        total = m.get('MemTotal', 1)
        cached = m.get('Cached', 0) + m.get('Buffers', 0) + m.get('SReclaimable', 0)
        free = m.get('MemFree', 0)
        apps = max(0, total - free - cached - arc)
        return {'total': total, 'apps': apps, 'zfs': arc, 'cached': cached, 'free': free}

    def disks(self):
        """Unraid's /var/local/emhttp/disks.ini: usage, health colour, temperature per disk."""
        ini, cur = {}, None
        for line in read(host_path('/var/local/emhttp/disks.ini')).splitlines():
            if line.startswith('['):
                cur = ini.setdefault(line.strip('[]"'), {})
            elif '=' in line and cur is not None:
                k, v = line.split('=', 1)
                cur[k.strip()] = v.strip().strip('"')
        by_serial = {d.get('id', ''): d for d in ini.values() if d.get('id')}
        order = self.cfg.get('bays', [])
        if order == 'auto':  # data disks, then pools, in Unraid's order (parity has no usage to show)
            order = [d['id'] for d in ini.values() if d.get('id') and d.get('type', '') not in ('Parity', 'Flash')][:8]
        bays = []
        for serial in order:
            d = by_serial.get(serial) if serial else None
            if not d:
                bays.append(None)
                continue
            size, free = int(d.get('fsSize', 0) or 0), int(d.get('fsFree', 0) or 0)
            used = 100 * (size - free) / size if size else 0
            colour = d.get('color', '')
            health = 1 if colour.startswith('green') else 2 if colour.startswith('yellow') else 3 if colour.startswith('red') else 0
            temp = d.get('temp', '*')
            bays.append({'used': used, 'health': health, 'temp': int(temp) if temp.isdigit() else None,
                         'spundown': d.get('spundown', '0') == '1'})
        return bays

    def network(self, dt):
        cur = {}
        for line in read(host_path('/proc/net/dev')).splitlines()[2:]:
            name, data = line.split(':', 1)
            f = data.split()
            cur[name.strip()] = (int(f[0]), int(f[8]))
        ports = []
        for name, label in self.port_list():
            rx0, tx0 = (self.prev_net or {}).get(name, cur.get(name, (0, 0)))
            rx1, tx1 = cur.get(name, (0, 0))
            up = read(host_path(f'/sys/class/net/{name}/carrier'), '0').strip() == '1'
            speed = read(host_path(f'/sys/class/net/{name}/speed'), '-1').strip()
            ports.append({'name': label, 'up': up, 'speed': fmt_speed(int(speed)) if speed.lstrip('-').isdigit() else '',
                          'down': max(0, (rx1 - rx0) * 8 / 1e6 / dt), 'upl': max(0, (tx1 - tx0) * 8 / 1e6 / dt)})
        self.prev_net = cur
        return ports

    def detect_ports(self):
        """Physical interfaces (they have a device behind them), in name order: eth0, eth1, ..."""
        names = [n for n in os.listdir(host_path(host_path('/sys/class/net'))) if os.path.exists(host_path(f'/sys/class/net/{n}/device'))
                 and not VIRTUAL_ADAPTER.search(n)] if os.path.isdir(host_path(host_path('/sys/class/net'))) else []
        names.sort(key=lambda n: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', n)])
        return [(n, n[:6]) for n in names[:3]]

    def addressing(self):
        route = run(['ip', '-4', 'route', 'show', 'default'])
        dev = re.search(r'dev (\S+)', route)
        ip = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', run(['ip', '-4', '-o', 'addr', 'show', 'dev', dev[1]]) if dev else '')
        addrs = collections.defaultdict(list)
        for ifname, addr in re.findall(r'^\d+:\s+(\S+)\s+inet (\d+\.\d+\.\d+\.\d+)', run(['ip', '-4', '-o', 'addr']), re.M):
            addrs[ifname].append(addr)
        return {'ip': ip[1] if ip else lan_ip(), 'public': self.public_ip(),
                'netbird': netbird_ip(addrs, self.cfg.get('netbird_if', 'auto'))}

    def temps(self, bays):
        try:
            self.sensors = json.loads(run(['sensors', '-j']) or '{}')
        except ValueError:
            self.sensors = {}
        return super().temps(bays)

    def sensor_value(self, spec):
        return linux_temp(self.sensors, spec) if spec.get('chip') else None

    def power(self, dt, bays):
        rapl = read(host_path('/sys/class/powercap/intel-rapl:0/energy_uj'), '').strip()
        cpu_w = 0
        if rapl.isdigit():
            e = int(rapl)
            if self.prev_rapl is not None and e >= self.prev_rapl:
                cpu_w = (e - self.prev_rapl) / 1e6 / dt
            self.prev_rapl = e
        return self.split_power(cpu_w, bays, self.ups())

    def ups_raw(self):
        return super().ups_raw() or parse_kv(run(['apcaccess']))  # NIS first; the apcaccess tool as a fallback

    def list_sources(self):
        print('Network interfaces (for "ports"):')
        for line in read(host_path('/proc/net/dev')).splitlines()[2:]:
            name = line.split(':', 1)[0].strip()
            up = read(host_path(f'/sys/class/net/{name}/carrier'), '0').strip() == '1'
            speed = read(host_path(f'/sys/class/net/{name}/speed'), '-1').strip()
            print(f'  {name:16} {"up" if up else "down":5} {fmt_speed(int(speed)) if speed.lstrip("-").isdigit() else "-"}')
        print("Disks from Unraid's disks.ini (for \"bays\": use the id):")
        cur = None
        for line in read(host_path('/var/local/emhttp/disks.ini')).splitlines():
            if line.startswith('['):
                cur = line.strip('[]"')
            elif line.startswith('id=') and cur and line[3:].strip('"'):
                print(f'  {cur:12} {line[3:].strip(chr(34))}')
        print('sensors -j (for "temps": chip and feature):')
        try:
            data = json.loads(run(['sensors', '-j']) or '{}')
        except ValueError:
            data = {}
        for chip, feats in data.items():
            for feat, vals in feats.items():
                if isinstance(vals, dict):
                    v = [x for k, x in vals.items() if k.startswith('temp') and k.endswith('_input')]
                    if v:
                        print(f'  {chip:28} {feat:24} {v[0]:g}')
        u = self.ups()
        print('UPS:', u if u else 'none found (apcupsd)')
        print('RAPL (CPU watts):', 'yes' if os.path.exists(host_path('/sys/class/powercap/intel-rapl:0/energy_uj')) else 'not available')

    def system(self):
        ver = re.search(r'version="([^"]+)"', read(host_path('/etc/unraid-version')))
        up = float((read(host_path('/proc/uptime'), '0').split() or ['0'])[0])
        if ver:
            name = f'Unraid {ver[1]}'
        else:  # another Linux
            rel = dict(re.findall(r'^(\w+)="?([^"\n]*)"?', read(host_path('/etc/os-release')), re.M))
            name = f"{rel.get('NAME', os.uname().sysname)} {rel.get('VERSION_ID', '')}".strip()
        return {'version': name, 'uptime': fmt_uptime(up)}


# ---------------------------------------------------------------- real data: Windows
class Windows(Source):
    """Windows: psutil for CPU, memory, drives, network and uptime; LibreHardwareMonitor's web server for
    temperatures, CPU watts and clocks; apcupsd (NIS) or a USB UPS that Windows shows as a battery."""
    AUTO_TEMPS = AUTO_TEMPS_WINDOWS

    def __init__(self, cfg):
        super().__init__(cfg)
        try:
            import psutil
        except ImportError:
            log(f'psutil is not installed for this Python ({sys.executable}). Install it with:')
            log(f'    "{sys.executable}" -m pip install -r requirements.txt')
            sys.exit(1)
        self.ps = psutil
        self.prev_net = None
        self.lhm_at, self.lhm_data, self.lhm_warned = 0, [], False
        psutil.cpu_percent(percpu=True)  # start the measurement window

    # -- LibreHardwareMonitor ------------------------------------------------
    def lhm(self):
        """All sensors from LibreHardwareMonitor's web server as [(path, sensor id, value)], cached for 1.5 s.
        path = 'Hardware/Group/Sensor', e.g. 'Intel Core i5-12600K/Temperatures/CPU Package'."""
        if time.time() - self.lhm_at < 1.5:
            return self.lhm_data
        self.lhm_at = time.time()
        url = self.cfg.get('lhm_url', 'http://127.0.0.1:8085/data.json')
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                tree = json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as e:
            if not self.lhm_warned:
                log(f'LibreHardwareMonitor not reachable at {url} ({e}): temperatures and CPU watts show 0. '
                    'Start it and enable Options > Remote Web Server.')
                self.lhm_warned = True
            self.lhm_data = []
            return self.lhm_data
        self.lhm_warned = False
        out = []

        def walk(node, names):
            names = names + [node.get('Text', '')]
            if node.get('SensorId'):
                raw = node.get('RawValue', node.get('Value'))
                out.append(('/'.join(names[2:]), node['SensorId'], num(raw, None)))
            for child in node.get('Children', []):
                walk(child, names)
        walk(tree, [])  # names[0] = 'Sensor' (root), names[1] = computer name
        self.lhm_data = [s for s in out if s[2] is not None]
        return self.lhm_data

    def lhm_match(self, patterns):
        """Values whose path or sensor id matches one of the glob patterns (case-insensitive)."""
        if isinstance(patterns, str):
            patterns = [patterns]
        pats = [p.lower() for p in patterns or []]
        return [v for path, sid, v in self.lhm() if any(fnmatch.fnmatch(path.lower(), p) or fnmatch.fnmatch(sid.lower(), p)
                                                         for p in pats)]

    # -- values ------------------------------------------------------------------
    def cpu(self):
        per = self.ps.cpu_percent(percpu=True) or [0]
        phys = self.ps.cpu_count(logical=False) or len(per)
        # Windows numbers a core's hyper-threads next to each other: average them into physical cores.
        n = len(per) // phys if phys and len(per) % phys == 0 else 1
        cores = [sum(per[i * n:(i + 1) * n]) / n for i in range(len(per) // n)]
        clocks = self.lhm_match(self.cfg.get('lhm_cpu_clock', ['*/clocks/core #*', '*/clocks/p-core #*']))
        if clocks:
            ghz = sum(clocks) / len(clocks) / 1000
        else:  # Windows itself only reports the base clock
            f = self.ps.cpu_freq()
            ghz = f.current / 1000 if f else 0
        return {'total': sum(per) / len(per), 'cores': cores, 'ghz': ghz}

    def memory(self):
        vm = self.ps.virtual_memory()
        cached = max(0, vm.available - vm.free)  # standby list: memory Windows uses as cache
        return {'total': vm.total, 'apps': vm.total - vm.available, 'zfs': 0, 'cached': cached, 'free': vm.free}

    def disks(self):
        """`bays`: a drive or folder per bay ("C:\\\\", "D:\\\\"), or {"path": ..., "temp": <LHM pattern>}."""
        order = self.cfg.get('bays', [])
        if order == 'auto':  # fixed drives (not USB sticks or DVD drives), in letter order
            order = [d.mountpoint for d in self.ps.disk_partitions() if 'fixed' in d.opts or os.name != 'nt'][:8]
        bays = []
        for b in order:
            spec = b if isinstance(b, dict) else {'path': b}
            if not spec.get('path'):
                bays.append(None)
                continue
            try:
                used = self.ps.disk_usage(spec['path']).percent
            except OSError:
                bays.append(None)
                continue
            temps = self.lhm_match(spec['temp']) if spec.get('temp') else []
            bays.append({'used': used, 'health': 1, 'temp': max(temps) if temps else None, 'spundown': False})
        return bays

    def network(self, dt):
        io = self.ps.net_io_counters(pernic=True)
        stats = self.ps.net_if_stats()
        ports = []
        for name, label in self.port_list():
            c = io.get(name)
            cur = (c.bytes_recv, c.bytes_sent) if c else (0, 0)
            rx0, tx0 = (self.prev_net or {}).get(name, cur)
            st = stats.get(name)
            ports.append({'name': label, 'up': bool(st and st.isup),
                          'speed': fmt_speed(st.speed) if st and st.speed else '',
                          'down': max(0, (cur[0] - rx0) * 8 / 1e6 / dt), 'upl': max(0, (cur[1] - tx0) * 8 / 1e6 / dt)})
        self.prev_net = {n: (c.bytes_recv, c.bytes_sent) for n, c in io.items()}
        return ports

    def ipv4(self):
        import socket
        return {n: [a.address for a in al if a.family == socket.AF_INET] for n, al in self.ps.net_if_addrs().items()}

    def detect_ports(self):
        """Real adapters (no virtual, VPN or Bluetooth ones): the one with the default route first, then other
        connected ones, then disconnected ones. Labels: eth0, eth1, ... and wifi."""
        stats, addrs, lan = self.ps.net_if_stats(), self.ipv4(), lan_ip()
        real = [n for n in stats if not VIRTUAL_ADAPTER.search(n)]
        real.sort(key=lambda n: (lan not in addrs.get(n, []), not stats[n].isup, n))
        out, eth = [], 0
        for n in real[:3]:
            if re.search(r'wi-?fi|wlan|wireless', n, re.I):
                out.append((n, 'wifi'))
            else:
                out.append((n, f'eth{eth}'))
                eth += 1
        return out

    def addressing(self):
        return {'ip': lan_ip(), 'public': self.public_ip(),
                'netbird': netbird_ip(self.ipv4(), self.cfg.get('netbird_if', 'auto'))}

    def sensor_value(self, spec):
        t = self.lhm_match(spec['lhm']) if spec.get('lhm') else []
        return max(t) if t else None

    def power(self, dt, bays):
        w = self.lhm_match(self.cfg.get('lhm_cpu_power', ['*/powers/cpu package', '*/powers/package']))
        return self.split_power(max(w) if w else 0, bays, self.ups())

    def ups(self):
        u = super().ups()  # apcupsd for Windows, if installed
        if u:
            return u
        try:
            b = self.ps.sensors_battery()  # a USB UPS shows up as a battery
        except Exception:
            b = None
        if b is None or not self.cfg.get('ups_from_battery', True):
            return None
        mins = b.secsleft / 60 if isinstance(b.secsleft, (int, float)) and b.secsleft > 0 else 0
        return {'state': 'on line' if b.power_plugged else 'on battery', 'icon': 1 if b.power_plugged else 2,
                'batt': b.percent, 'runtime': mins, 'watts': None}

    def list_sources(self):
        import socket
        print('Names are shown exactly as they go in config.json.')
        print('Network adapters (for "ports"):')
        for name, st in sorted(self.ps.net_if_stats().items()):
            ip = [a.address for a in self.ps.net_if_addrs().get(name, []) if a.family == socket.AF_INET]
            print(f'  {json.dumps(name):34} {"up" if st.isup else "down":5} {fmt_speed(st.speed) or "-":5} {ip[0] if ip else ""}')
        print('Drives (for "bays"):')
        for d in self.ps.disk_partitions():
            try:
                print(f'  {json.dumps(d.mountpoint):10} {d.fstype:6} {self.ps.disk_usage(d.mountpoint).percent:5.1f} % used')
            except OSError:
                pass
        self.lhm_at = 0
        sensors = self.lhm()
        print(f'LibreHardwareMonitor sensors (for "temps", "lhm_cpu_power", bay "temp"): {len(sensors)} found')
        for path, sid, v in sensors:
            if any(k in sid for k in ('/temperature/', '/power/', '/clock/')):
                print(f'  {json.dumps(path):62} {sid:36} {v:g}')
        u = self.ups()
        print('UPS:', u if u else 'none found (apcupsd on ' + f"{self.cfg.get('ups_host', '127.0.0.1')}:{self.cfg.get('ups_port', 3551)}, or a USB UPS battery)")

    def system(self):
        import platform
        name = f'Windows {platform.release()}'
        try:
            import winreg
            build = sys.getwindowsversion().build
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion')
            edition = winreg.QueryValueEx(k, 'EditionID')[0]
            name = f"Windows {'11' if build >= 22000 else platform.release()} " + \
                {'Professional': 'Pro', 'Core': 'Home', 'Enterprise': 'Ent', 'Education': 'Edu'}.get(edition, '')
        except Exception:
            pass
        return {'version': name.strip(), 'uptime': fmt_uptime(time.time() - self.ps.boot_time())}


# ---------------------------------------------------------------- simulated data (--demo)
class Demo:
    def __init__(self, cfg):
        self.t0 = time.time()
        self.cfg = cfg
        self.rw = collections.defaultdict(lambda: random.uniform(20, 40))

    def walk(self, key, lo, hi, step):
        self.rw[key] = max(lo, min(hi, self.rw[key] + random.uniform(-step, step)))
        return self.rw[key]

    def cpu(self):
        spike = 45 * max(0, math.sin((time.time() - self.t0) / 20)) ** 8
        cores = [min(100, self.walk(f'c{i}', 2, 60, 8) + spike) for i in range(4)]
        return {'total': sum(cores) / 4, 'cores': cores, 'ghz': 3.5 + sum(cores) / 400 * 0.9}

    def memory(self):
        total = 32 * 2**30
        apps = self.walk('apps', 7, 12, 0.2) * 2**30
        return {'total': total, 'apps': apps, 'zfs': 3.0 * 2**30, 'cached': 1.0 * 2**30, 'free': total - apps - 4 * 2**30}

    def disks(self):
        used = [58, 64, 45, 52, 71, 88, 33, None]
        return [None if u is None else {'used': u, 'health': 2 if u > 85 else 1, 'temp': 36 + i % 4, 'spundown': i % 3 == 0}
                for i, u in enumerate(used)]

    def network(self, dt):
        d = self.walk('down', 5, 900, 120)
        return [{'name': 'eth0', 'up': True, 'speed': '10G', 'down': d * 0.9, 'upl': d * 0.12},
                {'name': 'eth1', 'up': True, 'speed': '2.5G', 'down': d * 0.1, 'upl': d * 0.02},
                {'name': 'eth2', 'up': False, 'speed': '2.5G', 'down': 0, 'upl': 0}]

    def addressing(self):
        return {'ip': '192.168.1.20', 'public': '203.0.113.254', 'netbird': '100.92.14.7'}

    def temps(self, bays):
        base = [52, 48, 38, 61, 44, 55, 41]
        lim = [(80, 95), (80, 95), (60, 75), (85, 100), (70, 85), (85, 100), (45, 55)]
        return [{'v': self.walk(f't{i}', b - 4, b + 6, 1), 'warn': w, 'crit': c} for i, (b, (w, c)) in enumerate(zip(base, lim))]

    def power(self, dt, bays):
        cpu = 20 + self.rw['c0'] * 0.6
        parts = [cpu, 34, 38]
        return {'total': sum(parts), 'parts': parts,
                'ups': {'state': 'on line', 'icon': 1, 'batt': 100, 'runtime': 42}}

    def list_sources(self):
        print('--demo uses simulated values: there are no sources to list. Run without --demo.')

    def system(self):
        return {'version': 'Unraid 7.2.2', 'uptime': fmt_uptime(12 * 86400 + 4 * 3600 + time.time() - self.t0)}


# ---------------------------------------------------------------- update loop
def update(scr, src, cfg, state, fast_only=False):
    now = time.time()
    dt = max(0.5, now - state.get('last', now - cfg['interval_s']))
    state['last'] = now

    # CPU
    c = src.cpu()
    scr.word('cpu_total', c['total'])
    scr.word('cpu_bar', c['total'])
    scr.word('cpu_clock', c['ghz'] * 10)
    scr.curve_point('cpu_hist', c['total'])
    for i, v in enumerate(c['cores'][:4]):
        scr.word(f'core_C{i}_pct', v)
        scr.curve_point(f'core_C{i}_spark', v)

    # Network
    ports = src.network(dt)
    down = sum(p['down'] for p in ports)
    up = sum(p['upl'] for p in ports)
    scr.word('net_down', min(9999, down))
    scr.word('net_up', min(9999, up))
    scale = cfg.get('net_graph_max_mbps', 1000)
    scr.curve_point('net_hist_download', min(100, down / scale * 100))
    scr.curve_point('net_hist_upload', min(100, up / scale * 100))
    tot = down + up
    blank = {'name': '', 'up': None, 'speed': '', 'down': 0, 'upl': 0}
    for i, p in enumerate((ports + [blank] * 3)[:3], 1):  # rows without an adapter are cleared
        scr.word(f'port{i}_dot', 4 if p['up'] is None else 1 if p['up'] else 0)
        scr.text(f'port{i}_name', p['name'], 6)
        scr.text(f'port{i}_speed', p['speed'], 4)
        scr.word(f'port{i}_down', min(9999, p['down']))
        scr.word(f'port{i}_up', min(9999, p['upl']))
        scr.word(f'port{i}_share', (p['down'] + p['upl']) / tot * 100 if tot else 0)

    # Status bar clock (every tick)
    t = datetime.now()
    scr.text('rtc_date', t.strftime('%a, %b ') + str(t.day), 12)
    scr.text('rtc_time', t.strftime('%I:%M %p').lstrip('0'), 8)

    if fast_only:
        return

    # Memory
    m = src.memory()
    gb = 2 ** 30
    used = m['apps'] + m['zfs'] + m['cached']
    scr.decimal('mem_used', used / gb)
    for k in ('apps', 'zfs', 'cached', 'free'):
        scr.decimal(f'mem_{k}', m[k] / gb)
    scr.word('mem_bar1', used / m['total'] * 100)
    scr.word('mem_bar2', (m['apps'] + m['zfs']) / m['total'] * 100)
    scr.word('mem_bar3', m['apps'] / m['total'] * 100)

    # Disks
    bays = src.disks()
    for i in range(8):
        b = bays[i] if i < len(bays) else None
        scr.word(f'disk_D{i + 1}', b['used'] if b else 0)
        scr.word(f'health_D{i + 1}', b['health'] if b else 0)

    # Temperatures
    for i, tt in enumerate(src.temps(bays)[:7], 1):
        v = tt['v'] if tt['v'] is not None else 0
        scr.word(f'temp{i}', v)
        scr.word(f'temp{i}_bar', min(100, v))

    # Power
    p = src.power(dt, bays)
    scr.word('power_total', p['total'])
    if now - state.get('power_pt', 0) >= cfg.get('power_graph_point_s', 26):
        state['power_pt'] = now
        scr.curve_point('power_hist', min(100, p['total'] / cfg.get('power_graph_max_w', 200) * 100))
    for i, w in enumerate(p['parts'], 1):
        scr.word(f'part{i}', w)
        scr.word(f'part{i}_bar', round((w / p['total'] * 100 if p['total'] else 0) / 5))
    u = p['ups']
    scr.word('ups_dot', u['icon'] if u else 0)
    scr.text('ups_state', u['state'] if u else 'no UPS', 11)
    scr.word('ups_batt', u['batt'] if u else 0)
    scr.word('ups_bar', u['batt'] if u else 0)
    scr.word('ups_runtime', u['runtime'] if u else 0)

    # Status bar + addressing (cheap, but only needs the slow tick)
    s = src.system()
    scr.text('sys_version', s['version'], 16)
    scr.text('sys_uptime', s['uptime'], 14)
    a = src.addressing()
    for k in ('ip', 'public', 'netbird'):
        scr.text(f'net_{k}', a[k], 15)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=os.path.join(HERE, 'config.json'))
    ap.add_argument('--port', help='serial port, e.g. /dev/ttyUSB0 or COM5 (overrides config)')
    ap.add_argument('--baud', type=int, help='baud rate (overrides config)')
    ap.add_argument('--demo', action='store_true', help='send simulated values (works on any OS)')
    ap.add_argument('--dry-run', action='store_true', help='print frames instead of sending them')
    ap.add_argument('--once', action='store_true', help='send one full update and exit')
    ap.add_argument('--page', type=int, choices=(0, 1), help='switch the screen to page 0 (dark) or 1 (light) at start')
    ap.add_argument('--debug', action='store_true', help='print every frame sent and every byte received')
    ap.add_argument('--list-ports', action='store_true', help='list serial ports and exit')
    ap.add_argument('--setup', action='store_true',
                    help='install what is missing, detect the hardware, write config.json, start automatically')
    ap.add_argument('--uninstall', action='store_true',
                    help='undo --setup: stop the feeder, remove the autostart; asks about the rest')
    ap.add_argument('--yes', action='store_true', help='with --uninstall: remove everything without asking')
    ap.add_argument('--list-sources', action='store_true',
                    help='show the adapter, drive and sensor names to put in config.json, and exit')
    ap.add_argument('--log', help='append messages to this file instead of the console (for a background task)')
    args = ap.parse_args()
    if args.log:
        sys.stdout = sys.stderr = open(args.log, 'a', buffering=1, encoding='utf-8')
    elif sys.stdout is None:  # pythonw.exe without --log: no console to print to
        sys.stdout = sys.stderr = open(os.devnull, 'w')
    if args.list_ports:
        list_ports()
        return

    if args.setup or args.uninstall:
        import nasdash_setup
        sys.exit(nasdash_setup.main(args.config, uninstall=args.uninstall, assume_yes=args.yes))
    cfg_path = args.config
    cfg = load_config(cfg_path)
    addresses = json.load(open(os.path.join(HERE, 'addresses.json')))
    src = Demo(cfg) if args.demo else Windows(cfg) if os.name == 'nt' else Unraid(cfg)
    if args.list_sources:
        src.list_sources()
        return
    if os.name != 'posix' and not args.dry_run:
        try:
            import serial  # noqa: F401
        except ImportError:
            log(f'pyserial is not installed for this Python ({sys.executable}). Install it with:')
            log(f'    "{sys.executable}" -m pip install pyserial')
            sys.exit(1)
    if not args.dry_run and not args.once:
        single_instance()
    scr = Screen(args.port or cfg['port'], args.baud or cfg['baud'], args.dry_run, addresses,
                 cfg.get('curve_scale', 'height'), args.debug)
    log(f'nasdash started ({"demo" if args.demo else "real " + type(src).__name__} data, '
        f'{"config.json" if os.path.exists(cfg_path) else "no config.json: everything auto-detected"})')

    def tick(fast_only):
        try:
            update(scr, src, cfg, state, fast_only)
        except Exception:  # a broken sensor must not stop the dashboard
            msg = traceback.format_exc().strip().splitlines()[-1]
            if msg != state.get('last_error'):
                log('update failed:\n' + traceback.format_exc().rstrip())
                state['last_error'] = msg

    state = {}
    src.cpu(), src.network(1)  # prime the counters
    time.sleep(1 if not args.once else 0.2)
    was_connected = scr.connected()
    if was_connected and args.page is not None:
        scr.set_page(args.page)
    tick(False)
    if args.once:
        return
    last_slow = last_full = time.time()
    resend_at = None
    while True:
        time.sleep(cfg['interval_s'])
        if not scr.connected():
            was_connected = False
            continue
        if not was_connected:  # (re)connected: the screen may have been off, send everything
            was_connected = True
            resend_at = time.time()
        if scr.incoming():  # a tap on Light/Dark: the new page needs its graphs again
            resend_at = time.time() + 0.4
        slow = time.time() - last_slow >= cfg['slow_interval_s']
        if slow:
            last_slow = time.time()
        tick(not slow)
        if time.time() - last_full >= cfg.get('full_refresh_s', 60):  # covers a screen that rebooted unnoticed
            resend_at = resend_at or time.time()
        if resend_at and time.time() >= resend_at:
            resend_at = None
            last_full = time.time()
            scr.resend_all()


def single_instance():
    """A second copy (e.g. the startup script run twice) would interleave frames: exit instead."""
    global _lock
    import tempfile
    _lock = open(os.path.join(tempfile.gettempdir(), 'nasdash.lock'), 'a+')
    try:
        if os.name == 'nt':
            import msvcrt
            _lock.seek(0)
            msvcrt.locking(_lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log('nasdash is already running - exiting')
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
