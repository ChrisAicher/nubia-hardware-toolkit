# Rear illumination

## Evidence and scope

The operator confirmed the `ColorfulLightService` Binder preview commands on a Z2571N running Android 16. The protocol metadata below was independently checked against the model-specific `P830F01` lighting assets in the official lighting APK and DEX class/field metadata in the extracted framework. Vendor binaries are not distributed. The app package is `cn.nubia.colorfullight`.

## Binder interface

Service: `ColorfulLightService`  
Interface descriptor: `com.zte.hardware.IColorfulLightManager`

All listed methods return a boolean. Transaction identifiers are firmware-specific, not stable Android API contracts.

| Transaction | Method | Argument types in order |
|---:|---|---|
| 1 | `requestColorfulLight` | int |
| 2 | `previewColorfulLight` | boolean, String |
| 3 | `setShoulderConfig` | String |
| 4 | `applySceneColorfulLight` | String, boolean |
| 5 | `notifySceneConfig` | String |
| 6 | `setAudioColor` | int, int, int |

Only transaction 2 has been confirmed on physical hardware so far. The semantics of the other transactions and caller restrictions must be investigated before invoking them. A successful Binder response does not itself prove a visible hardware effect.

## Preview test

```sh
export ANDROID_SERIAL=127.0.0.1:5555
adb shell service call ColorfulLightService 2 i32 1 s16 04002001
adb shell service call ColorfulLightService 2 i32 1 s16 04002006
adb shell service call ColorfulLightService 2 i32 1 s16 04003001
adb shell service call ColorfulLightService 2 i32 0 s16 04002001
```

These select constant red, constant cyan, breathing red and exit preview, respectively. These initial tests used the ADB shell UID. A subsequent test established access from a normal application UID (see below).

## Configuration

The observed preset format is `LLTTTCCC`: two location characters, three effect characters, three colour characters. Location `04` is named `EYE`. Example: `04002001` selects constant red. The complete format of custom effects is not yet established.

### Effect catalogue

| ID | Vendor identifier | Preview test on Z2571N |
|---|---|---|
| 001 | AUDIO_REACTIVE | Works (operator report) |
| 002 | CONSTANT | Works (operator report) |
| 003 | BREATH | Works (operator report) |
| 004 | FLASH | Works (operator report) |
| 005 | ALTERNATE | Did not work with simple preset preview |
| 006 | FLOW | Did not work with simple preset preview |
| 007 | RIPPLE | Did not work with simple preset preview |
| 008 | ECHO | Did not work with simple preset preview |
| 009 | JUMP | Did not work with simple preset preview |
| 00a | STROBE | Works (operator report) |
| 00b | CYCLE_FLASH | Did not work with simple preset preview |
| 101 | STEADY | Did not work with simple preset preview |
| 102 | PULSE | Did not work with simple preset preview |
| 103 | RHYTHM | Did not work with simple preset preview |
| 104 | FLASHING | Did not work with simple preset preview |
| 201 | CONFIG | Simple preset preview did not work; custom sequence format untested |

The operator tested the 16 enumerated effects via transaction 2 using the Python/PyDroid preset test. Effects 005 and above did not work, except 00a (STROBE); the lower four are treated as working based on this report. Exact visual behaviour and per-effect return values were not separately recorded. This matches the five IDs exposed in the gaming UI. Negative results are specific to the tested preset format, location 04 and firmware; they do not prove that the effect engine or other invocation formats cannot support these effects. In particular, type 201 requires further investigation. Avoid repeated strobe testing around anyone sensitive to flashing lights.

### Default palette

| ID | UI RGB | Driver RGB |
|---|---|---|
| 001 | FF5A4D | FF0000 |
| 002 | FF9B4F | FF4500 |
| 003 | FFD980 | FF6F11 |
| 004 | E8EDFF | FFFFFF |
| 005 | A9FF4D | 7FFF00 |
| 006 | 54E4FF | 00FFFF |
| 007 | F0B6FF | FF7493 |

The operator verified colour 000 as off, and reported no working colours above 008 in exploratory preview tests. The result for 008 itself was not explicitly recorded. The vendor XML also defines UI entries 008, 009, 00a and 00b; their driver mappings have not been established. Arbitrary RGB and brightness remain untested.

## Global settings

Relevant keys: `switch_main_lamp_enable`, `smart_illuminate_enabled`, `lighting_color_game`, `lighting_config_game`, `lighting_game_ui_json`, `lighting_scene_config_json`, `lighting_scene_config_json_version`.

The observed scene JSON (version 7) contains a scene list, enable flags and a `driver_color` array. The operator's manual sound-scene change altered the configuration from `04001006` to `04002001`. Do not overwrite this JSON without a backup and explicit restoration procedure.

## Custom effects

Firmware metadata confirms `com.android.server.colorfullight.utils.LightEffectController` with methods including `parseEffectConfig`, `executeLightEffectLoop`, `checkCustomLightEffect`, `startOrRestart` and `stop`. Type 201 is defined in the lighting XML. Further DEX instruction inspection of `services.jar` (LightEffectController) and the official APK (SettingsConfig) establishes the following:

- Preview sequences are read from `Settings.Global` key `scene_type_config_PREVIEW`. Named scenes use `scene_type_config_<SCENE>`.
- `parseEffectConfig` splits a comma-separated sequence into `TTT_N` entries. The effect code is trimmed and must be three characters long. N is parsed as a decimal Java long and multiplied by 500 to obtain the delay in milliseconds.
- `replaceMiddleThreeChars` replaces only characters 2–4 (zero-based) of the eight-character base code. The location and colour remain unchanged.
- `executeLightEffectLoop` converts each resulting code from hexadecimal, dispatches it to the old/new lighting driver interface, and sleeps for the specified delay. This is system-side sequencing, not direct arbitrary RGB control.
- The APK's `SettingsConfig.saveScenePreviewTypeConfig` writes the same global setting via `Settings.Global.putString`.

Example inferred from bytecode (not yet hardware-tested): store `002_4,003_8` in `scene_type_config_PREVIEW`, then activate `04201001` via preview transaction 2. Expected sequence: constant red for 2 s followed by breathing red for 4 s. The preview should be stopped and the original setting restored after testing.

The normal application UID has been verified for preview Binder calls only; writing the global sequence setting ordinarily requires WRITE_SECURE_SETTINGS or equivalent privileges. Sequence duration bounds, loop behaviour on the physical device, and a fully ADB-independent configuration path remain unverified.

## Ordinary application UID test

The operator executed the following commands directly in the PyDroid terminal, without an ADB shell, `su`, or a Shizuku command wrapper:

```sh
id
/system/bin/service call ColorfulLightService 2 i32 1 s16 04002001
/system/bin/service call ColorfulLightService 2 i32 0 s16 04002001
/system/bin/service call ColorfulLightService 2 i32 0 s16 04002002
```

The identity reported was an ordinary application UID (not root or shell). Each call returned `Parcel( 00000000 00000001 )`, consistent with a successful Binder reply and boolean true. The operator confirmed visible LED operation. The third command is a preview-stop request, not a test of orange illumination.

This confirms that a native executable launched under the PyDroid application UID can invoke the preview transaction successfully. A standalone application can investigate the same subprocess approach without an ADB runtime dependency. Direct in-process Java/Kotlin Binder access, operation with ADB and Shizuku explicitly stopped, persistence across reboot and compatibility across app SELinux domains remain to be tested. No claim is made about the other five transactions.
