#!/usr/bin/env python3
"""Read-only local snapshot of Android firmware and package registration state."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

PROPS = (
    "ro.product.model", "ro.build.version.release", "ro.build.version.sdk",
    "ro.build.fingerprint", "ro.build.version.incremental", "ro.build.date.utc",
    "ro.boot.slot_suffix", "ro.boot.bootreason", "sys.boot.reason",
    "sys.boot.reason.last", "persist.sys.boot.reason.history",
)
FIELDS = re.compile(
    r"^\s*(?:codePath|versionCode|versionName|firstInstallTime|lastUpdateTime|"
    r"installerPackageName|initiatingPackageName|originatingPackageName|User 0)[:=].*$"
)
PACKAGE = re.compile(r"^\s*Package \[([^\]]+)\]")
ALARM = re.compile(r"com\.zte\.(?:zdm|zdmdaemon|powersavemode)|AUTO_RESTART_FIRED", re.I)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", help="ADB target from adb devices")
    parser.add_argument("--out", type=Path, default=Path("firmware-evidence"))
    args = parser.parse_args()
    base = ["adb", *(["-s", args.serial] if args.serial else [])]
    errors: dict[str, str] = {}

    def shell(*command: str, timeout: int = 90) -> str:
        key = " ".join(command)
        try:
            result = subprocess.run(
                [*base, "shell", *command], capture_output=True, text=True,
                errors="replace", timeout=timeout, check=True,
            )
            return result.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            errors[key] = str(exc)
            return ""

    properties = {}
    for line in shell("getprop").splitlines():
        match = re.fullmatch(r"\[([^\]]+)\]: \[(.*)\]", line)
        if match and match[1] in PROPS:
            properties[match[1]] = match[2]

    packages: dict[str, list[str]] = {}
    current = None
    for line in shell("dumpsys", "package", timeout=180).splitlines():
        if match := PACKAGE.match(line):
            current = match[1]
            packages.setdefault(current, [])
        elif current and FIELDS.match(line):
            packages[current].append(line.strip())

    now = datetime.now(timezone.utc)
    snapshot = {
        "captured_at": now.isoformat(),
        "properties": properties,
        "package_metadata": packages,
        "package_installers": shell("pm", "list", "packages", "-f", "-i").splitlines(),
        "matching_alarms": [
            line.strip() for line in shell("dumpsys", "alarm").splitlines()
            if ALARM.search(line)
        ],
        "errors": errors,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / (now.strftime("%Y%m%dT%H%M%S_%fZ") + ".json")
    with path.open("x", encoding="utf-8") as file:
        json.dump(snapshot, file, indent=2, ensure_ascii=False)
        file.write("\n")
    print(f"Saved {path} ({len(packages)} packages; {len(errors)} command errors)")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
