# Android Access Monitor

Read-only, rootless ADB evidence collector for Android SensorService and camera/microphone AppOps. Developed following a motion-sensor telemetry investigation on Nubia ZBoard. No microphone audio, camera frames or sensor samples are recorded by the monitor.

This is the follow-up monitor archived on 14 December, not the original overnight shell logger. The original logger was not recovered as a file. The default allowlist has been cleared for publication and test fixtures use synthetic local identifiers.

## Requirements

Python 3.10+ and Android Platform Tools (`adb`) on a trusted host. Termux is supported as a proposed workflow with `pkg install python android-tools`; an external host is preferable for overnight experiments and reboot recovery. Enable ADB and establish an authorised connection first. No additional Python dependencies.

## Run

```sh
adb devices
adb shell cmd package resolve-activity --brief -a android.media.action.STILL_IMAGE_CAMERA
python monitor.py --allow YOUR_CAMERA_PACKAGE --log monitor.log
```

Replace `YOUR_CAMERA_PACKAGE` with the exact installed camera package (not the activity component after `/`). Verify the resolved app is actually the trusted camera. Use `--serial SERIAL` for multiple devices. The public version has an empty default allowlist; `--allow` is repeatable. `--no-default-allow` is retained for compatibility. Sensors are never filtered by the allowlist. Unexpected proxy packages are retained where recognised.

On Termux, with shared storage already authorised:

```sh
nohup python monitor.py --allow YOUR_CAMERA_PACKAGE --log /sdcard/Download/gyro_investigation/access_monitor.log > monitor-console.log 2>&1 < /dev/null &
echo $! > monitor.pid
```

Stop using Ctrl+C in the foreground or `kill -TERM "$(cat monitor.pid)"` after checking the PID is still the monitor. The local process can be killed or suspended; an on-phone Termux process does not survive a reboot. An external host keeps polling on disconnect and resumes when ADB becomes available again. Wireless ADB may require manual reconnection after reboot. Use a single device or explicit serial.

## Evidence model

* `BASELINE_RECORD`: already visible at the first successful query, not a new event.
* `NEW_OBSERVATION`: newly visible record, not necessarily a new physical access at the observation timestamp.
* `CONNECTION_NO_LONGER_VISIBLE`: a SensorService connection row disappeared or changed; not necessarily an unregister call.
* `SOURCE_ERROR` / `SOURCE_RECOVERED`: diagnostic gaps.
* `BOOT_BASELINE` / `REBOOT_DETECTED`: boot count, reason and uptime evidence.
* `HEARTBEAT`: liveness and poll duration, roughly every minute.

Log format is JSON Lines, a plain text file. Sensor registration records retain UID, PID, sensor, sampling period, action and original reported time when exposed by Android. The camera/mic parser reads package-attributed AppOps access/reject rows and discrete history where supported. The optional `--raw-dir raw` captures the latest unfiltered diagnostic responses for parser verification, including allowlisted app metadata; keep it private. Do not treat mode=allow as actual access.

## Limitations

Polling is not a complete event stream. Short accesses may be missed; histories may be bounded, coalesced, or quantised, and formatting varies by Android version and OEM. AppOps accesses do not prove audio or video content was captured. A successful sensor registration does not prove event delivery. ADB cannot guarantee visibility of every HAL/direct channel or vendor-specific pathway. The parser is an initial implementation using the supplied Nubia registration format and AOSP AppOps formats, not yet validated on the physical phone. Confirm positive controls for each source and use raw snapshots privately if expected accesses do not appear. Polling may affect power and idle behaviour. Default interval is five seconds between poll starts when feasible; expensive dumps or disconnections can make it longer. Use longer intervals for battery-sensitive tests.

Do not publish raw APKs, logs, device fingerprints, installed package inventories or identifiers without review. The separate ZBoard investigation should contain redacted evidence, hashes and methodology, not vendor binaries.

## Tests

```sh
python -m unittest discover -s tests
```

## References

- https://developer.android.com/tools/dumpsys
- https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/android/app/AppOps.md
- https://source.android.com/docs/core/camera/debugging
