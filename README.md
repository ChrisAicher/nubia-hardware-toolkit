# Nubia Hardware Toolkit

> **Under construction / experimental research.** This is an early reverse-engineering project, not a finished Android application.

An independent investigation of Nubia shoulder triggers, rear RGB illumination and undocumented lighting effects, with the aim of building a native Android controller that requires neither root nor a permanently running ADB or Shizuku service.

## Device under investigation

- Model identifier: `Z2571N`
- Android 16 (API 36)
- Vendor lighting configuration: `P830F01` (matches observed settings)

Compatibility with other models or firmware versions is not assumed.

## Current status

| Feature | Evidence |
|---|---|
| F7/F8 trigger press and release | Confirmed on hardware via ADB shell |
| Android keyboard mapping | Confirmed from device key layout |
| Rear LED preview, preset colours and effects | Confirmed on hardware via Binder calls from ADB shell |
| Vendor trigger callback and LED Binder interface | Identified in firmware DEX metadata |
| Lighting effect catalogue | 16 discovered; 5 working in reported preset tests, 11 unsuccessful with the tested invocation |
| Arbitrary RGB, brightness and custom sequences | Under investigation |
| Rear LED preview from an ordinary Android app UID | Confirmed using `/system/bin/service` in PyDroid; no ADB invocation |
| Native in-process Java/Kotlin Binder access | Not yet tested |
| Trigger detection under an ordinary application UID | Not yet tested |
| ADB-free LED preview | Demonstrated; repeat with privileged services stopped and after reboot pending |
| Fully ADB-free toolkit | Design goal; trigger backend still under investigation |

## Python controller

[`tools/led_controller.py`](tools/led_controller.py) runs directly in PyDroid or Termux using Python 3.10+ and the standard library. It invokes Android's `/system/bin/service` without ADB or Shizuku.

```sh
python led_controller.py                 # Cycle through known colours
python led_controller.py --effects       # Test working effects
python led_controller.py --all-effects   # Include failed/experimental effects
```

Effect tests include flashing and strobe presets. The `X_` prefix marks effects that failed with the currently tested invocation method on Z2571N, not effects that are necessarily unsupported by the hardware. All discovered effect IDs remain available in the enum.

## Documentation

- [Lighting protocol and effect catalogue](docs/lighting.md)
- [Shoulder trigger investigation](docs/triggers.md)
- [Architecture and test roadmap](docs/roadmap.md)
- [Related projects and prior art](docs/related-work.md)

The `tools/led-preview.sh` script is a development-only reference test. It uses ADB explicitly and is not intended as the runtime architecture of the application.

## Related firmware research

- [Firmware, reboot and preload investigation](docs/firmware/README.md) (separate from the hardware-controller implementation).
- [ZBoard sensor registrations and v207/v212 privacy investigation](docs/privacy/zboard/README.md) (hash-verified binary comparison, redacted runtime evidence and reproduction tools).

## Development principles

Prefer public Android APIs where possible. Test direct vendor Binder access under an ordinary application UID before considering a one-time permission grant or an optional Shizuku backend. Detect unsupported firmware and report access failures rather than silently falling back to privileged commands. No root requirement, internet dependency, or always-running ADB connection is intended for the final application.

Only original source code and independently written technical findings belong in this repository. Do not commit extracted vendor APKs, framework JARs, firmware images, personal logs or credentials. This project is unofficial and is not affiliated with Nubia or ZTE.

No application build or release is provided yet. Licensing is to be selected by the repository owner before publishing an open-source release.
