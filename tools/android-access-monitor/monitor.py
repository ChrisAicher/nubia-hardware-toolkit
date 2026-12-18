#!/usr/bin/env python3
"""Read-only ADB metadata monitor; no sensor samples, audio or video captured."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path

DEFAULT_ALLOW: set[str] = set()
OPS = ('CAMERA', 'RECORD_AUDIO', 'PHONE_CALL_CAMERA', 'PHONE_CALL_MICROPHONE')
PACKAGE = re.compile(r'^\s*Package(?:\s+([^\s:]+):|:\s*([^\s:]+))\s*$', re.I)
UID = re.compile(r'^\s*Uid(?:\s+([^\s:]+):|:\s*([^\s:]+))\s*$', re.I)
HISTORY = re.compile(r'^\s*\d\d:\d\d:\d\d(?:\.\d+)?\s+[+-]\s+0x[0-9a-f]+.*\b(?:samplingPeriod|uid)=', re.I)
AGE = re.compile(r'\s+\([+-]\d[^)]*\)')
EVENT = re.compile(r'^(?:Access\s*[:\[]|Reject\s*[:\[]|(?:Running(?: start at)?|Active)\s*[:=]|(?:isRunning|isActive)\s*[:=])', re.I)


def sensor_records(raw: str) -> tuple[Counter, Counter]:
    """Keep every matching registration and connection, not just ZBoard."""
    lines = [line.strip() for line in raw.splitlines()]
    return (Counter(line for line in lines if HISTORY.match(line)),
            Counter(line for line in lines if 'has sensor access:' in line.lower()))


def appops_records(raw: str, allow: set[str]) -> Counter:
    """AOSP package/UID headers and current/discrete access rows. Unknown actor retained."""
    uid = package = attribution = None
    section = 'current'
    result = Counter()
    for original in raw.splitlines():
        line = original.strip()
        if line.startswith('Discrete accesses:'):
            section = 'discrete'
            uid = package = attribution = None
        elif match := UID.match(line):
            uid, package, attribution = (match[1] or match[2]), None, None
        elif match := PACKAGE.match(line):
            package, attribution = (match[1] or match[2]), None
        elif line.lower().startswith(('attribution ', 'attribution:', 'attributiontag', 'attribution tag')):
            attribution = line
        elif EVENT.match(line):
            # Keep unexpected proxy attribution even if the primary package is allowed.
            proxies = re.findall(r'\bpkg=([^,\s\]]+)', line)
            if package in allow and all(p in allow for p in proxies):
                continue
            stable = AGE.sub('', line)
            if stable.startswith('Running start at:'):
                stable = 'Running start at: <relative elapsed time omitted>'
            result[(section, uid or '?', package or '?', attribution or '', stable)] += 1
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--serial', help='ADB serial; omit for a single connected device')
    p.add_argument('--interval', type=float, default=5, help='Minimum seconds between poll starts')
    p.add_argument('--log', type=Path, default=Path('monitor.log'))
    p.add_argument('--allow', action='append', default=[], metavar='PACKAGE', help='Exclude exact package from camera/mic records only (repeatable)')
    p.add_argument('--no-default-allow', action='store_true')
    p.add_argument('--raw-dir', type=Path, help='Optional sensitive unfiltered diagnostic snapshots, overwritten on each successful poll')
    args = p.parse_args()
    if args.interval < 1:
        p.error('--interval must be at least one second')
    allow = (set() if args.no_default_allow else DEFAULT_ALLOW.copy()) | set(args.allow)
    adb = ['adb'] + (['-s', args.serial] if args.serial else [])
    args.log.parent.mkdir(parents=True, exist_ok=True)
    if args.raw_dir:
        args.raw_dir.mkdir(parents=True, exist_ok=True)
    stop = False
    def stop_handler(*_):
        nonlocal stop
        stop = True
    signal.signal(signal.SIGTERM, stop_handler)
    signal.signal(signal.SIGINT, stop_handler)
    previous: dict[str, Counter] = {}
    failures: dict[str, str] = {}
    boot = None
    last_beat = 0.0
    history_supported: dict[str, bool] = {}
    with args.log.open('a', encoding='utf-8', buffering=1) as log:
        def emit(kind: str, **fields):
            row = {'observed_at': dt.datetime.now().astimezone().isoformat(timespec='milliseconds'), 'kind': kind, **fields}
            log.write(json.dumps(row, ensure_ascii=False) + '\n')
        def shell(*cmd: str) -> str:
            proc = subprocess.run([*adb, 'shell', *cmd], capture_output=True, text=True, errors='replace', timeout=20)
            out = proc.stdout
            if proc.returncode or re.search(r'(?im)^\s*(?:Permission Denial|Permission denied|Error:|Can.t find service|.*DUMP TIMEOUT)', out):
                raise RuntimeError((proc.stderr or out).strip()[:1000])
            return out
        def query(source: str, *cmd: str) -> str | None:
            try:
                value = shell(*cmd)
                if not value.strip():
                    raise RuntimeError('Empty diagnostic response')
                if source in failures:
                    emit('SOURCE_RECOVERED', source=source)
                    failures.pop(source)
                if args.raw_dir:
                    (args.raw_dir / (source + '.txt')).write_text(value, encoding='utf-8')
                return value
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
                message = str(exc)
                if failures.get(source) != message:
                    emit('SOURCE_ERROR', source=source, error=message)
                failures[source] = message
                return None
        def changes(source: str, values: Counter, *, connections=False):
            old = previous.get(source)
            if old is None:
                emit('BASELINE', source=source, count=sum(values.values()))
            for record, count in (values if old is None else values - old).items():
                emit('BASELINE_RECORD' if old is None else 'NEW_OBSERVATION', source=source, record=record, count=count)
            if old is not None:
                for record, count in (old - values).items():
                    if connections:
                        emit('CONNECTION_NO_LONGER_VISIBLE', source=source, record=record, count=count)
                    elif isinstance(record, tuple) and record[-1].startswith('Running start at:'):
                        emit('ACTIVE_OPERATION_NO_LONGER_VISIBLE', source=source, record=record, count=count)
            previous[source] = values
        emit('MONITOR_STARTED', allowlist=sorted(allow), interval=args.interval, serial=args.serial, raw_diagnostics=bool(args.raw_dir))
        try:
            while not stop:
                started = time.monotonic()
                identity = query('boot', 'settings get global boot_count; getprop ro.boot.bootreason; getprop sys.boot.reason; cat /proc/uptime')
                if identity is not None:
                    parts = identity.splitlines()
                    if len(parts) != 4:
                        emit('BOOT_PARSE_WARNING', raw=identity)
                    else:
                        try:
                            count, reason, system_reason, uptime = parts[0], parts[1], parts[2], float(parts[3].split()[0])
                            reboot = boot is not None and (count != boot[0] or uptime < boot[1])
                            if boot is None or reboot:
                                emit('REBOOT_DETECTED' if reboot else 'BOOT_BASELINE', boot_count=count, boot_reason=reason, system_boot_reason=system_reason, uptime_seconds=uptime)
                                if reboot:
                                    previous.clear()
                                    history_supported.clear()
                            boot = (count, uptime)
                        except (ValueError, IndexError):
                            emit('BOOT_PARSE_WARNING', raw=identity)
                    raw = query('sensorservice', 'dumpsys', '-t', '10', 'sensorservice')
                    if raw is not None:
                        history, connections = sensor_records(raw)
                        changes('sensor_registrations', history)
                        changes('sensor_connections', connections, connections=True)
                    for op in OPS:
                        if stop:
                            break
                        command = ['dumpsys', '-t', '10', 'appops', '--op', op]
                        if history_supported.get(op, True):
                            command += ['--include-discrete', '20']
                        raw = query(op, *command)
                        if raw is not None and re.search(r'(?im)^\s*(?:Unknown (?:argument|option|operation)|No argument|Bad operation)', raw):
                            if history_supported.get(op, True):
                                history_supported[op] = False
                                emit('DISCRETE_HISTORY_UNAVAILABLE', source=op)
                                raw = query(op, 'dumpsys', '-t', '10', 'appops', '--op', op)
                            if raw is not None and re.search(r'(?im)^\s*(?:Unknown (?:argument|option|operation)|No argument|Bad operation)', raw):
                                if failures.get(op) != 'Unsupported operation':
                                    emit('SOURCE_ERROR', source=op, error='Unsupported operation')
                                failures[op] = 'Unsupported operation'
                                raw = None
                        if raw is not None:
                            changes(op, appops_records(raw, allow), connections=False)
                if started - last_beat >= 60:
                    emit('HEARTBEAT', failed_sources=sorted(failures), poll_seconds=round(time.monotonic() - started, 3))
                    last_beat = started
                end = started + args.interval
                while not stop and time.monotonic() < end:
                    time.sleep(min(.25, max(0, end - time.monotonic())))
        finally:
            emit('MONITOR_STOPPED')


if __name__ == '__main__':
    main()
