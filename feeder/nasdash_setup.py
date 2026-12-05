"""One-step setup for the NAS Dashboard feeder (run through setup-windows.bat or setup-unraid.sh).

It installs what's missing, detects the hardware, writes config.json and makes the feeder start by itself:

  Windows (as administrator): PawnIO driver -> LibreHardwareMonitor (web server on, starts minimized at
          sign-in) -> hardware detection and config.json -> "NAS Dashboard" sign-in task, started now.
  Unraid  (as root):          copies the feeder to the flash drive -> hardware detection and config.json ->
          start at boot from /boot/config/go -> started now.

Settings you already put in config.json are kept; only what's missing or "auto" is filled in.
"""
import json, os, shutil, signal, subprocess, sys, tempfile, time, urllib.request, zipfile

import nasdash as nd

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = 'NAS Dashboard'
LHM_TASK = 'NAS Dashboard - LibreHardwareMonitor'
UNRAID_DIR = '/boot/config/nasdash'
GO_FILE = '/boot/config/go'
GO_MARK = '# NAS Dashboard feeder (added by setup-unraid.sh)'
PAWNIO_FALLBACK = ('https://raw.githubusercontent.com/LibreHardwareMonitor/LibreHardwareMonitor/master/'
                   'LibreHardwareMonitor.Windows.Forms/Resources/PawnIO_setup.exe')


def step(msg):
    print(f'\n== {msg}', flush=True)


def ok(msg):
    print(f'   OK  {msg}', flush=True)


def warn(msg):
    print(f'   !!  {msg}', flush=True)


def latest_asset(repo, choose):
    """(tag, name, url) of the asset `choose(names)` picks in a GitHub repo's latest release."""
    req = urllib.request.Request(f'https://api.github.com/repos/{repo}/releases/latest',
                                 headers={'User-Agent': 'nas-dashboard-setup', 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        rel = json.load(r)
    assets = {a['name']: a['browser_download_url'] for a in rel.get('assets', [])}
    name = choose(list(assets))
    if not name:
        raise RuntimeError(f'no suitable file in {repo} {rel.get("tag_name")}: {", ".join(assets)}')
    return rel.get('tag_name', '?'), name, assets[name]


def download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'nas-dashboard-setup'})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)
    return dest


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


# ---------------------------------------------------------------- shared: detection and config.json
def probe_ports(candidates):
    """The screen answers writes (NoFeedBack: 0); a port that answers is the screen."""
    test = nd.frame(0x2030, b'--:--\x00\x00')  # the clock label: harmless, overwritten within 2 s
    for port, desc in candidates:
        try:
            ser = nd.open_serial(port, 115200)
        except Exception as e:
            warn(f'{port}: cannot open ({e})')
            continue
        try:
            ser.read(4096)
            ser.write(test)
            deadline, data = time.time() + 0.6, b''
            while time.time() < deadline and not data:
                time.sleep(0.05)
                data += ser.read(256)
        finally:
            ser.close()
        if data:
            return port, f'{desc} - the screen answered'
    return None, None


def detect(src, existing):
    """Fill in what config.json doesn't set (or sets to "auto"), and report what was found."""
    cfg = dict(existing)
    step('Screen (serial port)')
    if existing.get('port', 'auto') == 'auto':
        found = nd.serial_candidates()
        for p, d in found:
            print(f'   found {p}  {d}')
        port, why = probe_ports(found)
        if not port and found:
            port, why = found[0][0], f'{found[0][1]} - the only/most likely USB serial adapter'
        if port:
            cfg['port'] = port
            ok(f'{port} ({why})')
        else:
            warn('no USB serial port found: plug in the screen; the feeder keeps looking for it ("port": "auto")')
            cfg['port'] = 'auto'
    else:
        ok(f'{existing["port"]} (from config.json)')

    step('Network adapters')
    if existing.get('ports', 'auto') == 'auto':
        ports = src.detect_ports()
        cfg['ports'] = [{'name': n, 'label': l} for n, l in ports]
    for p in cfg['ports'] if cfg.get('ports') != 'auto' else []:
        name, label = (p.get('name'), p.get('label')) if isinstance(p, dict) else (p, p)
        ok(f'{name} -> shown as "{label}"')
    if not cfg.get('ports'):
        warn('no network adapter found')

    step('Drives')
    bays = src.disks()
    if existing.get('bays', 'auto') == 'auto':
        cfg['bays'] = 'auto'
    for i, b in enumerate(bays[:8], 1):
        if b:
            ok(f'D{i}: {b["used"]:.0f} % used' + (f', {b["temp"]:.0f} °C' if b.get('temp') is not None else ''))
    if not any(bays):
        warn('no drives found yet' + (' (Unraid lists them once the array has started)' if isinstance(src, nd.Unraid) else ''))

    step('Temperatures')
    labels = ['CPU', 'Chipset', 'Board', '10GbE', 'RAM', 'HBA', 'HDD max']
    cfg.setdefault('temps', 'auto')
    for label, t in zip(labels, src.temps(bays)):
        if t['v'] is None:
            print(f'   --  {label}: no sensor (shows 0)')
        else:
            ok(f'{label}: {t["v"]:.0f} °C')

    step('Power and UPS')
    p = src.power(1.0, bays)
    u = p['ups']
    ok(f'UPS: {u["state"]}, {u["batt"]:.0f} %, {u["runtime"]:.0f} min'
       + (f', {u["watts"]:.0f} W' if u.get('watts') is not None else '') if u else 'UPS: none found')
    print(f'   CPU {p["parts"][0]:.0f} W, drives ~{p["parts"][1]:.0f} W, other ~{p["parts"][2]:.0f} W')

    step('Addresses')
    a = src.addressing()
    ok(f'LAN {a["ip"]}, public {a["public"]}, NetBird {a["netbird"]}')
    return cfg


def write_config(path, cfg):
    keep = {k: v for k, v in cfg.items() if nd.DEFAULTS.get(k) != v or k in ('port', 'ports', 'bays', 'temps')}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(keep, f, indent=2)
        f.write('\n')
    ok(f'wrote {path}')


# ---------------------------------------------------------------- Windows
def lhm_settings(path, settings):
    """Set keys in LibreHardwareMonitor.config (a .NET appSettings file), keeping everything else."""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot() if os.path.exists(path) else ET.Element('configuration')
    app = root.find('appSettings')
    if app is None:
        app = ET.SubElement(root, 'appSettings')
    for key, value in settings.items():
        node = app.find(f"add[@key='{key}']")
        if node is None:
            node = ET.SubElement(app, 'add', key=key)
        node.set('value', value)
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def lhm_running(ps):
    for p in ps.process_iter(['name', 'exe']):
        if (p.info['name'] or '').lower() == 'librehardwaremonitor.exe':
            return p
    return None


def setup_windows(cfg_path):
    import ctypes
    import psutil
    if not ctypes.windll.shell32.IsUserAnAdmin():
        warn('run setup-windows.bat: setup needs administrator rights (driver, LibreHardwareMonitor task)')
        return 1
    run(['schtasks', '/end', '/tn', TASK])  # free the serial port while detecting

    step('PawnIO driver (lets LibreHardwareMonitor read CPU and motherboard sensors)')
    if run(['sc', 'query', 'PawnIO']).returncode == 0:
        ok('already installed')
    else:
        exe = os.path.join(tempfile.gettempdir(), 'PawnIO_setup.exe')
        try:
            tag, name, url = latest_asset('namazso/PawnIO.Setup',
                                          lambda names: next((n for n in names if n.lower().endswith('.exe')), None))
            print(f'   downloading PawnIO {tag}')
        except Exception as e:
            url = PAWNIO_FALLBACK
            print(f'   GitHub release lookup failed ({e}); using the copy bundled with LibreHardwareMonitor')
        try:
            download(url, exe)
            r = run([exe, '-install', '-silent'], timeout=300)
            if run(['sc', 'query', 'PawnIO']).returncode == 0:
                ok('installed')
            else:
                warn(f'PawnIO installer finished ({r.returncode}) but the driver is not listed: CPU/board temperatures may be missing')
        except Exception as e:
            warn(f'could not install PawnIO ({e}): CPU/board temperatures may be missing')

    step('LibreHardwareMonitor (temperatures, CPU watts, real clocks)')
    proc = lhm_running(psutil)
    exe = proc.info['exe'] if proc and proc.info.get('exe') else None
    default_dir = os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'LibreHardwareMonitor')
    if not exe and os.path.exists(os.path.join(default_dir, 'LibreHardwareMonitor.exe')):
        exe = os.path.join(default_dir, 'LibreHardwareMonitor.exe')
    if exe:
        ok(f'found {exe}')
    else:
        try:
            # LibreHardwareMonitor.zip runs on the .NET Framework built into Windows; the .NET 10 build needs a runtime
            tag, name, url = latest_asset('LibreHardwareMonitor/LibreHardwareMonitor', lambda names: (
                'LibreHardwareMonitor.zip' if 'LibreHardwareMonitor.zip' in names else
                next((n for n in names if n.endswith('.zip') and 'NET.' not in n and 'Lib' not in n[len('LibreHardwareMonitor'):]), None)))
            print(f'   downloading LibreHardwareMonitor {tag} ({name})')
            z = download(url, os.path.join(tempfile.gettempdir(), name))
            with zipfile.ZipFile(z) as zf:
                zf.extractall(default_dir)
            for root, _, files in os.walk(default_dir):
                if 'LibreHardwareMonitor.exe' in files:
                    exe = os.path.join(root, 'LibreHardwareMonitor.exe')
                    break
            ok(f'installed {exe}')
        except Exception as e:
            warn(f'could not install LibreHardwareMonitor ({e}): temperatures and CPU watts will show 0')
    if exe:
        if proc:  # it saves its settings on exit, so close it before changing them
            proc.terminate()
            psutil.wait_procs([proc], timeout=10)
        lhm_settings(os.path.splitext(exe)[0] + '.config', {
            'runWebServerMenuItem': 'true', 'listenerPort': '8085', 'listenerIp': '127.0.0.1',
            'startMinMenuItem': 'true', 'minTrayMenuItem': 'true', 'minCloseMenuItem': 'true'})
        ok('web server on 127.0.0.1:8085, starts minimized to the tray')
        r = run(['schtasks', '/create', '/f', '/tn', LHM_TASK, '/sc', 'onlogon', '/rl', 'highest', '/tr', f'"{exe}"'])
        if r.returncode == 0:
            ok(f'starts at every sign-in, elevated, without a UAC prompt (task "{LHM_TASK}")')
        else:
            warn(f'could not create the sign-in task: {r.stderr.strip() or r.stdout.strip()}')
        run(['schtasks', '/run', '/tn', LHM_TASK])
        cfg = nd.load_config(cfg_path)
        src = nd.Windows(cfg)
        for _ in range(40):
            src.lhm_at = 0
            if src.lhm():
                break
            time.sleep(1)
        n = len(src.lhm())
        (ok if n else warn)(f'{n} sensors readable' if n else 'its web server did not answer within 40 s')

    step('Detecting hardware')
    existing = json.load(open(cfg_path, encoding='utf-8')) if os.path.exists(cfg_path) else {}
    cfg = detect(nd.Windows(nd.load_config(cfg_path)), existing)
    write_config(cfg_path, cfg)

    step('Start automatically')
    pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    if not os.path.exists(pyw):
        pyw = sys.executable
    log = os.path.join(HERE, 'nasdash.log')
    r = run(['schtasks', '/create', '/f', '/tn', TASK, '/sc', 'onlogon', '/rl', 'limited',
             '/tr', f'"{pyw}" "{os.path.join(HERE, "nasdash.py")}" --log "{log}"'])
    if r.returncode:
        warn(f'could not create the "{TASK}" task: {r.stderr.strip() or r.stdout.strip()}')
        return 1
    run(['schtasks', '/run', '/tn', TASK])
    ok(f'"{TASK}" starts at every sign-in and is running now. Log: {log}')
    print('\nDone. The screen should fill in within a few seconds.')
    return 0


def uninstall_windows():
    for t in (TASK, LHM_TASK):
        run(['schtasks', '/end', '/tn', t])
        r = run(['schtasks', '/delete', '/f', '/tn', t])
        (ok if r.returncode == 0 else warn)(f'task "{t}" ' + ('removed' if r.returncode == 0 else 'not found'))
    print('LibreHardwareMonitor and the PawnIO driver stay installed (Settings > Apps to remove them).')
    return 0


# ---------------------------------------------------------------- Unraid
def stop_running_feeders():
    out = run(['pgrep', '-f', 'nasdash.py']).stdout.split()
    for pid in map(int, out):
        if pid != os.getpid():
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
    time.sleep(1)


def setup_unraid(cfg_path):
    if os.geteuid() != 0:
        warn('run as root (Unraid terminal)')
        return 1
    if not os.path.isdir('/boot/config'):
        warn('/boot/config not found: this does not look like Unraid. Run nasdash.py directly on other Linux systems.')
        return 1
    stop_running_feeders()

    step(f'Installing to {UNRAID_DIR} (the flash drive, so it survives reboots)')
    os.makedirs(UNRAID_DIR, exist_ok=True)
    if os.path.realpath(HERE) != os.path.realpath(UNRAID_DIR):
        for f in os.listdir(HERE):
            if f.endswith(('.py', '.json', '.sh', '.md', '.txt')) and f != 'config.json':
                shutil.copy2(os.path.join(HERE, f), os.path.join(UNRAID_DIR, f))
        if os.path.exists(cfg_path) and not os.path.exists(os.path.join(UNRAID_DIR, 'config.json')):
            shutil.copy2(cfg_path, os.path.join(UNRAID_DIR, 'config.json'))
    ok('files copied')
    cfg_path = os.path.join(UNRAID_DIR, 'config.json')

    step('Detecting hardware')
    existing = json.load(open(cfg_path, encoding='utf-8')) if os.path.exists(cfg_path) else {}
    src = nd.Unraid(nd.load_config(cfg_path))
    src.cpu(), src.network(1)
    cfg = detect(src, existing)
    write_config(cfg_path, cfg)

    step('Start at boot')
    go = open(GO_FILE).read() if os.path.exists(GO_FILE) else '#!/bin/bash\n'
    if GO_MARK in go:
        ok(f'already in {GO_FILE}')
    else:
        with open(GO_FILE, 'a') as f:
            f.write(f'\n{GO_MARK}\nbash {UNRAID_DIR}/unraid-start.sh\n')
        ok(f'added to {GO_FILE}')
    r = run(['bash', os.path.join(UNRAID_DIR, 'unraid-start.sh')])
    print('   ' + (r.stdout.strip() or r.stderr.strip()))
    print('\nDone. The screen should fill in within a few seconds. Log: /var/log/nasdash.log')
    return 0


def uninstall_unraid():
    stop_running_feeders()
    if os.path.exists(GO_FILE):
        lines = open(GO_FILE).read().split('\n')
        keep, skip = [], False
        for line in lines:
            if line == GO_MARK:
                skip = True
                continue
            if skip and 'nasdash' in line:
                skip = False
                continue
            keep.append(line)
        open(GO_FILE, 'w').write('\n'.join(keep))
        ok(f'removed from {GO_FILE}')
    shutil.rmtree(UNRAID_DIR, ignore_errors=True)
    ok(f'deleted {UNRAID_DIR}')
    return 0


def main(cfg_path, uninstall=False):
    if os.name == 'nt':
        return uninstall_windows() if uninstall else setup_windows(cfg_path)
    return uninstall_unraid() if uninstall else setup_unraid(cfg_path)
