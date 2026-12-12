# Shoulder triggers

## Verified hardware behaviour

| Property | F7 | F8 |
|---|---|---|
| Device name | `skey_sar0_ch0` | `skey_sar1_ch0` |
| Observed Linux path | `/dev/input/event5` | `/dev/input/event6` |
| Linux key code | 65 | 66 |
| Android key code | 137 | 138 |

Both devices are registered as keyboards and enabled, using `/system/usr/keylayout/Generic.kl`. Raw events contain press/release states and monotonic timestamps. The `nubia_game_scene` setting was observed as 0. Device paths may change after reboot; use device identification rather than fixed event numbers.

The raw event test uses `adb shell getevent -lt`. Access from an ordinary app has not been demonstrated.

## Candidate native APIs

1. Foreground Android `KeyEvent` delivery.
2. User-enabled AccessibilityService with key filtering, if the vendor input policy delivers F7/F8.
3. Vendor InputManager game-key callback.

The firmware contains `android.hardware.input.IInputGameKeyActionChangedListener` and the callback `onGameKeyActionChanged(int, int, int, int, int, float, float)`. DEX metadata confirms registration transaction 91 and unregistration transaction 92 on `android.hardware.input.IInputManager`, and callback transaction 1. The callback parameter meanings, actual registration arguments, access policy and event delivery are unverified. These transaction identifiers are firmware-specific. Do not assume compatibility with stock Android or other Nubia devices.

An accessibility service is Android-managed but still a background component. For system-wide trigger detection a running listener of some kind is necessary; the design goal is to avoid a separate privileged daemon, not to receive events while no application component exists.
