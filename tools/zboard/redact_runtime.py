"""Make a strict, target-only public copy of the recovered ZBoard text logs.

Unknown lines are omitted, never passed through. Input remains private.
Local PIDs/UIDs and sensor handles are dropped; report times and target SDK
class names are kept as the experimental evidence. No sensor samples are read.
"""
import argparse
import re
from collections import Counter
from pathlib import Path
import json

STAMP = r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}'
STATE = r'\d+ \([A-Z_]+\)'
CLASS = r'com\.facebook\.ads\.redexgen\.X\.T5'
EVENT = re.compile(
    rf'(\d{{2}}:\d{{2}}:\d{{2}}) ([+-]) 0x[0-9a-f]+ pid=\d+ uid=\d+ '
    rf'samplingPeriod=\s*(\d+|N/A)\s*us batchingPeriod=\s*(\d+|N/A)\s*us '
    rf'result=([A-Z_]+) \(sensor, package\): \((gyro_icm42607|acc_icm42607)\s*, ({CLASS})\)'
)
CONNECTION = re.compile(
    rf'\s*({CLASS}) \| WakeLockRefCount (\d+) \| uid \d+ \| cache size (\d+) '
    r'\| max cache size (\d+) \| has sensor access: (true|false)'
)


def redact(raw: str) -> tuple[str, dict]:
    lines, events, counts = [], set(), Counter()
    for line in raw.splitlines():
        if m := EVENT.fullmatch(line):
            stamp, action, period, batch, result, sensor, client = m.groups()
            row = f'{stamp} {action} {sensor} {client} sampling_us={period} batching_us={batch} result={result}'
            events.add(row)
            counts['history_rows'] += 1
        elif m := CONNECTION.fullmatch(line):
            client, wake, cache, max_cache, access = m.groups()
            row = f'{client} | WakeLockRefCount {wake} | cache size {cache} | max cache size {max_cache} | has sensor access: {access}'
            counts[f'connection_access_{access}'] += 1
        elif m := re.fullmatch(rf'({STAMP} \| HEARTBEAT \| {STATE}) \| PID: \d+', line):
            row = m[1]
            counts['heartbeats'] += 1
        elif re.fullmatch(rf'{STAMP} \| (?:MONITOR STARTED|CHANGE DETECTED|EXPERIMENT ENDED)', line):
            row = line
            counts[line.split('|')[-1].strip()] += 1
        elif re.fullmatch(rf'Process state: {STATE}|Sensor dump status: \d+|Device: Z2571N|Android: 16', line):
            row = line
        elif line.strip() in ('Terminated', '| MONITOR STOPPED'):
            row = line.strip()
        elif re.fullmatch(r'(?:Logger PID|Application PID): \d+', line):
            row = line.split(':')[0] + ': [omitted]'
        elif not line.strip() or re.fullmatch(r'=+', line):
            row = line
        else:
            counts['omitted_unrecognised_lines'] += 1
            continue
        lines.append(row)
    distinct = Counter(tuple(row.split()[1:3]) for row in events)
    summary = dict(counts)
    summary['distinct_history_rows'] = len(events)
    summary['distinct_rows_by_action_sensor'] = {f'{a} {s}': n for (a, s), n in sorted(distinct.items())}
    return '\n'.join(lines) + '\n', summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    redacted, summary = redact(args.log.read_text())
    args.out.write_text(redacted)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
