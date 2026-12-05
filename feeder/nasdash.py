#!/usr/bin/env python3
"""NAS Dashboard feeder: reads live stats and sends them to the 960x320 UART screen.

Runs on the Unraid server (real data) or anywhere with --demo (simulated data).

  python3 nasdash.py --port /dev/ttyUSB0            # Unraid, real stats
  py -3 nasdash.py --port COM3 --demo               # Windows test with fake data
  py -3 nasdash.py --port COM3 --demo --debug       # ... and print every frame sent / byte received
  py -3 nasdash.py --list-ports                     # which serial ports exist
  (on Windows use "py -3", not "py": plain "py" follows the #! line above and may pick another Python)
  python3 nasdash.py --dry-run --demo --once        # print frames, no screen needed

Linux (Unraid) needs nothing beyond Python 3: the serial port is driven with termios.
Windows needs pyserial (py -m pip install pyserial).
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
        try:
            self.ser = open_serial(self.port, self.baud)
            log(f'connected to {self.port} at {self.baud} baud')
            return True
        except Exception as e:
            self.next_try = time.time() + 5
            if not getattr(self, 'warned', False):
                log(f'cannot open {self.port}: {e} - retrying every 5 s')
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
    if mbps <= 0:
        return ''
    return f'{mbps / 1000:g}G' if mbps >= 1000 else f'{mbps}M'


# ---------------------------------------------------------------- real data (Unraid / Linux)
class Unraid:
    def __init__(self, cfg):
        self.cfg = cfg
        self.prev_cpu = None
        self.prev_net = None
        self.prev_rapl = None
        self.cores = self._core_map()

    def _core_map(self):
        """Group logical CPUs by physical core -> [[cpu ids of C0], [C1], ...]."""
        cores = collections.defaultdict(list)
        for p in glob.glob('/sys/devices/system/cpu/cpu[0-9]*/topology/core_id'):
            cpu = int(re.search(r'cpu(\d+)/', p)[1])
            cores[int(read(p, '0'))].append(cpu)
        return [sorted(v) for _, v in sorted(cores.items())]

    def cpu(self):
        rows = {}
        for line in read('/proc/stat').splitlines():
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
        mhz = [float(m) for m in re.findall(r'cpu MHz\s*:\s*([\d.]+)', read('/proc/cpuinfo'))]
        out['ghz'] = (sum(mhz) / len(mhz) / 1000) if mhz else 0
        return out

    def memory(self):
        m = {k: int(v) * 1024 for k, v in re.findall(r'^(\w+):\s+(\d+)', read('/proc/meminfo'), re.M)}
        arc = re.search(r'^size\s+\d+\s+(\d+)', read('/proc/spl/kstat/zfs/arcstats'), re.M)
        arc = int(arc[1]) if arc else 0
        total = m.get('MemTotal', 1)
        cached = m.get('Cached', 0) + m.get('Buffers', 0) + m.get('SReclaimable', 0)
        free = m.get('MemFree', 0)
        apps = max(0, total - free - cached - arc)
        return {'total': total, 'apps': apps, 'zfs': arc, 'cached': cached, 'free': free}

    def disks(self):
        """Unraid's /var/local/emhttp/disks.ini: usage, health colour, temperature per disk."""
        ini, cur = {}, None
        for line in read('/var/local/emhttp/disks.ini').splitlines():
            if line.startswith('['):
                cur = ini.setdefault(line.strip('[]"'), {})
            elif '=' in line and cur is not None:
                k, v = line.split('=', 1)
                cur[k.strip()] = v.strip().strip('"')
        by_serial = {d.get('id', ''): d for d in ini.values() if d.get('id')}
        bays = []
        for serial in self.cfg.get('bays', []):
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
        for line in read('/proc/net/dev').splitlines()[2:]:
            name, data = line.split(':', 1)
            f = data.split()
            cur[name.strip()] = (int(f[0]), int(f[8]))
        ports = []
        for name in self.cfg.get('ports', []):
            rx0, tx0 = (self.prev_net or {}).get(name, cur.get(name, (0, 0)))
            rx1, tx1 = cur.get(name, (0, 0))
            up = read(f'/sys/class/net/{name}/carrier', '0').strip() == '1'
            speed = read(f'/sys/class/net/{name}/speed', '-1').strip()
            ports.append({'name': name, 'up': up, 'speed': fmt_speed(int(speed)) if speed.lstrip('-').isdigit() else '',
                          'down': max(0, (rx1 - rx0) * 8 / 1e6 / dt), 'upl': max(0, (tx1 - tx0) * 8 / 1e6 / dt)})
        self.prev_net = cur
        return ports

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

    def addressing(self):
        route = run(['ip', '-4', 'route', 'show', 'default'])
        dev = re.search(r'dev (\S+)', route)
        ip = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', run(['ip', '-4', '-o', 'addr', 'show', 'dev', dev[1]]) if dev else '')
        nb = re.search(r'inet (\d+\.\d+\.\d+\.\d+)', run(['ip', '-4', '-o', 'addr', 'show', 'dev', self.cfg.get('netbird_if', 'wt0')]))
        return {'ip': ip[1] if ip else '-', 'public': self.public_ip(), 'netbird': nb[1] if nb else '-'}

    def temps(self, bays):
        try:
            data = json.loads(run(['sensors', '-j']) or '{}')
        except ValueError:
            data = {}
        out = []
        for spec in self.cfg.get('temps', []):
            v = None
            if spec.get('source') == 'hdd_max':
                t = [b['temp'] for b in bays if b and b['temp'] is not None]
                v = max(t) if t else None
            elif spec.get('chip'):
                for chip, feats in data.items():
                    if not fnmatch.fnmatch(chip, spec["chip"]):
                        continue
                    feat = feats.get(spec.get('feature', ''), {})
                    for k, val in feat.items() if isinstance(feat, dict) else []:
                        if k.endswith('_input'):
                            v = val
                            break
                    if v is not None:
                        break
            out.append({'v': v, 'warn': spec.get('warn', 80), 'crit': spec.get('crit', 95)})
        return out

    def power(self, dt, bays):
        rapl = read('/sys/class/powercap/intel-rapl:0/energy_uj', '').strip()
        cpu_w = 0
        if rapl.isdigit():
            e = int(rapl)
            if self.prev_rapl is not None and e >= self.prev_rapl:
                cpu_w = (e - self.prev_rapl) / 1e6 / dt
            self.prev_rapl = e
        ups = {}
        for line in run(['apcaccess']).splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                ups[k.strip()] = v.strip()
        # Only what can be queried: CPU from RAPL (measured), drives from Unraid's spin state (estimated
        # per drive), other = UPS-measured whole server minus both.
        est = self.cfg.get('power_estimates', {})
        drives = sum(est.get('drive_standby_w', 0.5) if b['spundown'] else est.get('drive_active_w', 4.0) for b in bays if b)
        total = None
        if ups.get('LOADPCT') and (ups.get('NOMPOWER') or self.cfg.get('ups_nominal_w')):
            nom = float(re.match(r'[\d.]+', ups.get('NOMPOWER', '') or '0')[0] or 0) or float(self.cfg.get('ups_nominal_w', 0))
            total = float(re.match(r'[\d.]+', ups['LOADPCT'])[0]) / 100 * nom
        if total is None:  # no UPS: nothing measures the rest, so use the configured guess
            total = cpu_w + drives + est.get('other_w', 40)
        other = max(0, total - cpu_w - drives)
        status = ups.get('STATUS', '')
        return {'total': total, 'parts': [cpu_w, drives, other],
                'ups': None if not ups else {
                    'state': 'on line' if 'ONLINE' in status else 'on battery' if 'ONBATT' in status else status.lower()[:11],
                    'icon': 1 if 'ONLINE' in status else 3 if 'LOWBATT' in status else 2,
                    'batt': float(re.match(r'[\d.]+', ups.get('BCHARGE', '0'))[0]),
                    'runtime': float(re.match(r'[\d.]+', ups.get('TIMELEFT', '0'))[0])}}

    def system(self):
        ver = re.search(r'version="([^"]+)"', read('/etc/unraid-version'))
        up = float((read('/proc/uptime', '0').split() or ['0'])[0])
        return {'version': f'Unraid {ver[1]}' if ver else os.uname().sysname, 'uptime': fmt_uptime(up)}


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
    for i, p in enumerate(ports[:3], 1):
        scr.word(f'port{i}_dot', 1 if p['up'] else 0)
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
    args = ap.parse_args()
    if args.list_ports:
        list_ports()
        return

    cfg_path = args.config if os.path.exists(args.config) else os.path.join(HERE, 'config.example.json')
    cfg = json.load(open(cfg_path))
    addresses = json.load(open(os.path.join(HERE, 'addresses.json')))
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
    src = Demo(cfg) if args.demo else Unraid(cfg)
    log(f'nasdash started ({"demo" if args.demo else "real"} data, config {os.path.basename(cfg_path)})')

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
    if os.name != 'posix':
        return
    import fcntl
    global _lock
    _lock = open('/tmp/nasdash.lock', 'w')
    try:
        fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log('nasdash is already running - exiting')
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
