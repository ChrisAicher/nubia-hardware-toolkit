"""Local ADB dashboard for Python 3.10+."""
from __future__ import annotations

import argparse
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import HTTPCookieProcessor, HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
PACKAGE = re.compile(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*')
APK_PATH = re.compile(r'/[A-Za-z0-9_./=+~-]+\.apk')
VPS_APK = '/tools/zip-to-apk?tab=apk-decompiler'
VPS_JOBS = '/tools/zip-to-apk/apk-decompiler/jobs'
BUGREPORT = 'Full Android bug report'
DIAGNOSTICS = {
    'Build, boot and firmware': {
        'properties.txt': ('shell', 'getprop'),
        'uptime.txt': ('shell', 'cat', '/proc/uptime'),
        'previous-boot.txt': ('logcat', '-L', '-d', '-t', '3000'),
        'boot-events.txt': ('shell', 'dumpsys', 'dropbox'),
        'installed-packages.txt': ('shell', 'pm', 'list', 'packages', '-f', '--show-versioncode'),
    },
    'Sensor, camera and microphone access': {
        'sensors.txt': ('shell', 'dumpsys', 'sensorservice'),
        'camera.txt': ('shell', 'dumpsys', 'media.camera'),
        'audio.txt': ('shell', 'dumpsys', 'audio'),
        'appops.txt': ('shell', 'dumpsys', 'appops', '--op', 'CAMERA'),
        'microphone-appops.txt': ('shell', 'dumpsys', 'appops', '--op', 'RECORD_AUDIO'),
    },
    'Battery and package events': {
        'battery.txt': ('shell', 'dumpsys', 'battery'),
        'battery-history.txt': ('shell', 'dumpsys', 'batterystats', '--history'),
        'package-events.txt': ('logcat', '-d', '-b', 'events', '-t', '3000',
                               'package_installed:I', 'package_updated:I', 'package_removed:I',
                               'boot_progress_start:I', '*:S'),
    },
}


def run(command: list[str], timeout: int = 45) -> str:
    result = subprocess.run(command, capture_output=True, text=True, errors='replace', timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip()[-2000:] or
                           f'{command[0]} exited with status {result.returncode}.')
    return result.stdout


class ToolLinks(HTMLParser):
    """Read the labelled tool links from the Network Lab launcher and compiler menu."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href = ''
        self.in_label = False
        self.label = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            self.href = (attrs.get('href') or '') if {'data-tool-id', 'data-tool'} & attrs.keys() else ''
            self.label = ''
        if tag == 'span' and self.href:
            self.in_label = bool({'nl-tool-title', 'nl-tool-name'} & set(attrs.get('class', '').split()))

    def handle_data(self, data):
        if self.in_label:
            self.label += data

    def handle_endtag(self, tag):
        if tag == 'span':
            self.in_label = False
        if tag == 'a' and self.href:
            if self.label.strip():
                self.links.append((self.label.strip(), self.href))
            self.href = ''


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Vps:
    def __init__(self, base: str):
        self.base = base.rstrip('/')
        self.opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()), NoRedirect())

    def request(self, path: str, data=None, headers=None):
        try:
            return self.opener.open(Request(self.base + path, data=data, headers=headers or {}), timeout=120)
        except HTTPError as exc:
            with exc:
                raise RuntimeError(f'Network Lab returned HTTP {exc.code}. Check the dashboard URL and VPN access.') from exc
        except URLError as exc:
            raise RuntimeError(f'Network Lab is unreachable ({exc.reason}).') from exc

    def tools(self):
        pages = ToolLinks()
        links = []
        warnings = []
        origin = urlsplit(self.base)
        for path in ('/tools', '/tools/zip-to-apk'):
            try:
                with self.request(path) as reply:
                    pages.feed(reply.read(4_000_000).decode('utf-8', 'replace'))
                if not pages.links:
                    warnings.append(f'Network Lab returned no tool links at {path}.')
                links.extend(pages.links)
                pages = ToolLinks()
            except RuntimeError as exc:
                warnings.append(str(exc))
        catalogue = {}
        for label, href in links:
            url = urlsplit(urljoin(self.base + '/', href))
            if (url.scheme, url.netloc) == (origin.scheme, origin.netloc):
                catalogue[url.geturl()] = label
        return {'tools': sorted(({'name': label, 'url': url} for url, label in catalogue.items()),
                                key=lambda tool: tool['name'].casefold()),
                'warning': ' '.join(dict.fromkeys(warnings)), 'dashboard': self.base + '/tools'}

    def decompile(self, apk: Path, destination: Path, progress, submitted):
        with self.request('/api/v1/session') as reply:
            csrf = json.load(reply)['csrf']
        boundary = secrets.token_hex(24)
        header = (f'--{boundary}\r\nContent-Disposition: form-data; name="source"; '
                  f'filename="{apk.name}"\r\nContent-Type: application/vnd.android.package-archive\r\n\r\n').encode()
        footer = f'\r\n--{boundary}--\r\n'.encode()
        with apk.open('rb') as source:
            def chunks():
                yield header
                yield from iter(lambda: source.read(1024 * 1024), b'')
                yield footer

            with self.request(VPS_JOBS, chunks(), {
                'X-CSRF-Token': csrf,
                'Content-Type': f'multipart/form-data; boundary={boundary}',
                'Content-Length': str(len(header) + apk.stat().st_size + len(footer)),
            }) as reply:
                job = json.load(reply)['job']
        number = job['id']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', number):
            raise RuntimeError('Network Lab returned an invalid job ID.')
        submitted(number)
        job_path = VPS_JOBS + '/' + number
        deadline = time.monotonic() + 1800
        while time.monotonic() < deadline:
            with self.request(job_path) as reply:
                job = json.load(reply)['job']
            state = job['state']
            progress(f'{apk.name} · VPS {state} · {number}')
            if state in {'completed', 'partial'}:
                temporary = destination.with_suffix('.part')
                try:
                    with self.request(job_path + '/download') as reply, temporary.open('wb') as output:
                        shutil.copyfileobj(reply, output)
                    if not zipfile.is_zipfile(temporary):
                        raise RuntimeError('Network Lab returned an invalid decompiler ZIP.')
                    temporary.replace(destination)
                finally:
                    temporary.unlink(missing_ok=True)
                return state
            if state not in {'queued', 'running'}:
                raise RuntimeError(f'VPS job {number} {state}. {job.get("message", "")}')
            time.sleep(2)
        raise RuntimeError(f'VPS job {number} is still available in the Network Lab queue.')


class Workbench:
    def __init__(self, args):
        self.args = args
        self.output = args.output.resolve()
        self.output.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.active: dict | None = None

    def adb(self, serial, *args, timeout=45):
        target = ['-s', serial] if serial else []
        return run([self.args.adb, *target, *args], timeout)

    def devices(self):
        devices = []
        for line in self.adb(None, 'devices', '-l').splitlines():
            if '\t' not in line and not re.search(r'\s{2,}', line):
                continue
            fields = line.split()
            if len(fields) >= 2:
                serial, state, *info = fields
                model = next((field[6:].replace('_', ' ') for field in info if field.startswith('model:')), serial)
                devices.append({'serial': serial, 'state': state, 'model': model})
        return devices

    def check_device(self, serial):
        if not any(item['serial'] == serial and item['state'] == 'device' for item in self.devices()):
            raise ValueError('Select a connected, authorised ADB device.')

    def packages(self, serial):
        self.check_device(serial)
        system = set(self.adb(serial, 'shell', 'pm', 'list', 'packages', '-s').splitlines())
        rows = []
        for line in self.adb(serial, 'shell', 'pm', 'list', 'packages', '--show-versioncode').splitlines():
            match = re.fullmatch(r'package:([\w.]+)(?:\s+versionCode:(\d+))?\s*', line)
            if match and PACKAGE.fullmatch(match[1]):
                rows.append({'name': match[1], 'version': match[2], 'system': f'package:{match[1]}' in system})
        return sorted(rows, key=lambda row: row['name'].casefold())

    def optional(self, command, folder, name, timeout=45):
        try:
            result = run(command, timeout)
            (folder / name).write_text(result, encoding='utf-8')
            return result, None
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            (folder / name).write_text(str(exc), encoding='utf-8')
            return '', f'{name}: {exc}'

    def capture(self, serial, package, mode, directory, progress):
        paths = self.adb(serial, 'shell', 'pm', 'path', package).splitlines()
        paths = list(dict.fromkeys(line[8:] for line in paths if line.startswith('package:')))
        if not paths or any(not APK_PATH.fullmatch(path) or '..' in PurePosixPath(path).parts for path in paths):
            raise RuntimeError(f'ADB returned no valid APK paths for {package}.')
        snapshot = self.adb(serial, 'shell', 'dumpsys', 'package', package)
        (directory / 'package.txt').write_text(snapshot, encoding='utf-8')
        metadata = {'package': package, 'apks': [], 'decompilation': [], 'warnings': []}
        for key in ('versionCode', 'versionName', 'minSdk', 'targetSdk', 'firstInstallTime', 'lastUpdateTime'):
            match = re.search(rf'\b{key}=([^\r\n]+)' if key not in {'versionCode', 'minSdk', 'targetSdk'}
                              else rf'\b{key}=(\d+)', snapshot)
            if match:
                metadata[key] = match[1].strip()
        # Keep each app's APKs directly beside its metadata.  The package
        # directory already provides isolation, while the basename returned by
        # Android preserves the APK's actual filename (including split names).
        apk_folder = directory
        for index, path in enumerate(paths, 1):
            name = PurePosixPath(path).name
            if (apk_folder / name).exists():
                name = f'{index}-{name}'
            filename = apk_folder / name
            progress(f'{package} · Pulling APK {index} of {len(paths)}')
            try:
                self.adb(serial, 'pull', path, str(filename), timeout=300)
                digest = hashlib.sha256()
                with filename.open('rb') as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b''):
                        digest.update(block)
                with zipfile.ZipFile(filename) as apk:
                    entries = apk.namelist()
                metadata['apks'].append({'file': name, 'remote_path': path, 'bytes': filename.stat().st_size,
                                         'sha256': digest.hexdigest(),
                                         'abis': sorted({x.split('/')[1] for x in entries
                                                         if x.startswith('lib/') and x.endswith('.so')}),
                                         'dex': sorted(x for x in entries if re.fullmatch(r'classes\d*\.dex', x))})
            except (OSError, RuntimeError, subprocess.TimeoutExpired, zipfile.BadZipFile) as exc:
                filename.unlink(missing_ok=True)
                metadata['warnings'].append(f'{name}: {exc}')
                continue
            metadata_tools = [([self.args.aapt, 'dump', 'badging'], 'badging'),
                              ([self.args.aapt, 'dump', 'permissions'], 'permissions'),
                              ([self.args.apksigner, 'verify', '--print-certs'], 'signer')]
            for command, label in metadata_tools:
                if shutil.which(command[0]):
                    _, error = self.optional([*command, str(filename)], directory, f'{name}.{label}.txt')
                    if error:
                        metadata['warnings'].append(error)
            if mode != 'none':
                self.decompile(filename, mode, directory, metadata, progress)
        self.write_json(directory / 'metadata.json', metadata)
        if not metadata['apks']:
            raise RuntimeError(f'No APKs could be saved for {package}.')
        return metadata

    def decompile(self, filename, mode, directory, metadata, progress):
        record = {'file': filename.name, 'backend': mode}
        metadata['decompilation'].append(record)
        progress(f'{filename.name} · Decompiling with {mode}')
        try:
            if mode == 'vps':
                record['state'] = Vps(self.args.vps).decompile(
                    filename, directory / f'{filename.stem}-decompiled.zip', progress,
                    lambda number: record.update(job_id=number))
            else:
                out = directory / f'{filename.stem}-jadx'
                _, failure = self.optional([self.args.jadx, '-d', str(out), str(filename)], directory,
                                           f'{filename.name}.jadx.txt', timeout=600)
                record['state'] = 'completed' if not failure else 'partial' if out.exists() else 'failed'
                if failure:
                    metadata['warnings'].append(failure)
            if record['state'] == 'partial':
                metadata['warnings'].append(f'{filename.name}: decompiler returned partial output.')
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            record.update(state='failed', error=str(exc))
            metadata['warnings'].append(f'{filename.name}: {exc}')

    @staticmethod
    def write_json(path, data):
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        temporary.replace(path)

    def start(self, data):
        serial = data.get('serial')
        self.check_device(serial)
        kind = data.get('kind')
        mode = data.get('mode', 'none')
        items = data.get('items')
        if kind == 'capture':
            if (not isinstance(items, list) or not 1 <= len(items) <= 100 or
                    not all(isinstance(item, str) and PACKAGE.fullmatch(item) for item in items)):
                raise ValueError('Select between 1 and 100 installed packages.')
            if mode not in {'none', 'local', 'vps'}:
                raise ValueError('Invalid decompiler selection.')
            if mode == 'vps' and not self.args.vps:
                raise ValueError('Start Workbench with --vps to use the VPS decompiler.')
            if mode == 'local' and not shutil.which(self.args.jadx):
                raise ValueError('Install JADX or set --jadx to its executable.')
        elif kind == 'diagnostics':
            if (not isinstance(items, list) or not items or
                    not all(isinstance(item, str) and (item in DIAGNOSTICS or item == BUGREPORT) for item in items)):
                raise ValueError('Select at least one diagnostics group.')
        else:
            raise ValueError('Unknown operation.')
        with self.lock:
            if self.active and self.active['state'] == 'running':
                raise ValueError('A capture is already running.')
            stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ')
            name = f'{stamp}-{kind}-{uuid.uuid4().hex[:8]}'
            folder = self.output / name
            folder.mkdir(mode=0o700)
            self.active = {'id': name, 'state': 'running', 'message': 'Starting…', 'warnings': []}
            threading.Thread(target=self.process, args=(serial, kind, list(dict.fromkeys(items)), mode, folder),
                             daemon=True).start()
            return self.active.copy()

    def process(self, serial, kind, items, mode, folder):
        def progress(message):
            with self.lock:
                self.active['message'] = message

        summary = {'id': folder.name, 'state': 'completed', 'warnings': [], 'items': []}
        try:
            for index, item in enumerate(items, 1):
                progress(f'{item} · {index} of {len(items)}')
                try:
                    if kind == 'capture':
                        directory = folder / item
                        directory.mkdir()
                        result = self.capture(serial, item, mode, directory, progress)
                        summary['items'].append(result)
                        summary['warnings'].extend(f'{item} · {line}' for line in result['warnings'])
                    elif item == BUGREPORT:
                        destination = folder / 'bugreport.zip'
                        try:
                            self.adb(serial, 'bugreport', str(destination), timeout=600)
                            if not zipfile.is_zipfile(destination):
                                raise RuntimeError('ADB did not produce a bug report ZIP.')
                            summary['items'].append(item)
                        finally:
                            if not zipfile.is_zipfile(destination):
                                destination.unlink(missing_ok=True)
                    else:
                        summary['items'].append(item)
                        for name, command in DIAGNOSTICS[item].items():
                            _, error = self.optional([self.args.adb, '-s', serial, *command], folder, name)
                            if error:
                                summary['warnings'].append(error)
                except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
                    summary['warnings'].append(f'{item} · {exc}')
        except Exception as exc:
            summary.update(state='failed', message=str(exc))
        if summary['warnings'] and summary['state'] != 'failed':
            summary['state'] = 'partial' if summary['items'] else 'failed'
        summary.setdefault('message', f'Saved to {folder}')
        try:
            self.write_json(folder / 'report.json', summary)
        except OSError as exc:
            summary.update(state='failed', message=str(exc))
        with self.lock:
            self.active = summary


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def reply(self, body, mime='application/json; charset=utf-8', status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json(self, data, status=200):
        self.reply(json.dumps(data).encode(), status=status)

    def allowed(self):
        host = f'127.0.0.1:{self.server.server_port}'
        valid = self.headers.get('Host') == host and self.headers.get('Origin') in (None, 'http://' + host)
        if not valid:
            self.json({'error': 'Open Workbench using its printed local address.'}, 403)
        return valid

    def do_GET(self):
        if not self.allowed():
            return
        app = self.server.app
        parts = urlsplit(self.path)
        try:
            if parts.path in {'/', '/ui.js'}:
                name = 'index.html' if parts.path == '/' else 'ui.js'
                mime = 'text/html' if name == 'index.html' else 'text/javascript'
                self.reply((ROOT / name).read_bytes(), mime + '; charset=utf-8')
            elif parts.path == '/api/devices':
                self.json(app.devices())
            elif parts.path == '/api/packages':
                self.json(app.packages(parse_qs(parts.query).get('serial', [''])[0]))
            elif parts.path == '/api/config':
                self.json({'output': str(app.output), 'vps': bool(app.args.vps), 'local': bool(shutil.which(app.args.jadx)),
                           'diagnostics': [*DIAGNOSTICS, BUGREPORT], 'apk_decompiler': app.args.vps + VPS_APK if app.args.vps else ''})
            elif parts.path == '/api/tools':
                self.json(Vps(app.args.vps).tools() if app.args.vps else {'tools': []})
            elif parts.path == '/api/job/archive':
                self.archive(app, parse_qs(parts.query).get('id', [''])[0])
            elif parts.path == '/api/job':
                with app.lock:
                    snapshot = app.active.copy() if app.active else None
                self.json(snapshot)
            else:
                self.json({'error': 'Page not found.'}, 404)
        except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            self.json({'error': str(exc)}, 400)

    def archive(self, app, job_id):
        with app.lock:
            job = app.active
            if not job or job['id'] != job_id or job['state'] == 'running':
                self.json({'error': 'This capture is unavailable for download.'}, 404)
                return
        with tempfile.TemporaryDirectory(prefix='adb-workbench-') as staged:
            archive = Path(shutil.make_archive(str(Path(staged) / job_id), 'zip', app.output, job_id))
            with archive.open('rb') as source:
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Length', str(archive.stat().st_size))
                self.send_header('Content-Disposition', f'attachment; filename="{job_id}.zip"')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                try:
                    shutil.copyfileobj(source, self.wfile)
                except (ConnectionError, TimeoutError):
                    return

    def do_POST(self):
        if not self.allowed():
            return
        if self.path != '/api/job' or self.headers.get_content_type() != 'application/json':
            self.json({'error': 'Unknown action or content type.'}, 400)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 32768:
                raise ValueError('Invalid request length.')
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError('Invalid job request.')
            self.json(self.server.app.start(data), 202)
        except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            self.json({'error': str(exc)}, 400)

    def log_message(self, fmt, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--adb', default=os.environ.get('ADB', 'adb'))
    parser.add_argument('--aapt', default='aapt')
    parser.add_argument('--apksigner', default='apksigner')
    parser.add_argument('--jadx', default='jadx')
    parser.add_argument('--output', type=Path, default=Path.home() / 'ADB-Workbench')
    parser.add_argument('--vps', default=os.environ.get('NETWORK_LAB_URL', ''))
    args = parser.parse_args()
    if args.vps:
        parts = urlsplit(args.vps)
        if (parts.scheme not in {'http', 'https'} or not parts.hostname or parts.username is not None
                or parts.query or parts.fragment):
            parser.error('--vps must be a Network Lab dashboard URL without credentials, query or fragment.')
        args.vps = args.vps.rstrip('/')
    with ThreadingHTTPServer(('127.0.0.1', args.port), Handler) as server:
        server.app = Workbench(args)
        print(f'ADB Workbench  http://127.0.0.1:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
