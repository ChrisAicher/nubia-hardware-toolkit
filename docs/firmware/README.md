# Firmware investigation — Z2571N

Independent, read-only investigation of the Nubia Z2571N running Android 16. This is separate from the hardware-control toolkit and from any future manufacturer-independent Android Diagnostics application.

## Investigations

- [Overnight reboots and preloaded applications](reboot-and-preloads.md)

- [Preload static review and debloating considerations](preload-static-review.md)

## Reproduction

Run `python tools/firmware_snapshot.py --serial SERIAL` from Termux or a computer with ADB installed and a connected device. Use `adb devices` to identify the serial. The collector records selected build/boot properties, package paths, installer attribution and package timestamps, plus matching alarm entries. Each snapshot is saved locally as JSON in `firmware-evidence/`.

Take a snapshot before and after a reboot or firmware update. Compare package presence, version, path, installation timestamps and installer fields. A changed timestamp alone is not proof of installation or network download.

Raw snapshots contain package inventory and may reveal personal information. Keep them local; publish only reviewed and sanitised findings. Do not commit proprietary firmware, extracted APKs, decompiled vendor code, bug reports or credentials.

The collector makes no settings changes, sends no reboot requests and requires neither root nor Shizuku.
