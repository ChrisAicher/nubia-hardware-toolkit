# ZBoard: sensor-registration investigation and v207 → v212 comparison

**Device:** Nubia Z2571N, Android 16. **Package:** `com.zte.mifavor.globalzboard`. Original observations: 13–14 December 2026 (device time UTC+01:00). Recovery/reproduction: 18 December 2026.

## Executive findings

1. The original, pre-update ZBoard APK contained an embedded Meta Audience Network DEX. Its class `com.facebook.ads.redexgen.X.T5` contains direct calls to Android's accelerometer and gyroscope registration APIs. The original SensorService log independently attributes successful registration requests to this class.
2. The overnight experiment ended after a last heartbeat at 02:01:21. Subsequent owner-reported boot properties identify an OTA reboot. The two recovered APKs independently establish that a different ZBoard version was obtained after the update. They do **not** establish that the experiment caused the reboot, that the OTA was targeted, or that the change was prompted by this research.
3. Six SDK-associated class namespaces disappeared from the newer APK: Meta, AnyThink (TopOn), InMobi, Vungle, AppNext and Tramini. The new APK also contains fewer direct sensor listener registration sites. Google Ads and ByteDance/Pangle-related code remain.
4. Neither the old nor the new APK was executed during the comparative binary analysis. The runtime registration log does not establish sensor-event delivery, sensor values collected, network transmission, or motive. All recorded connection rows specifically show `has sensor access: false`.

## Verified APK identity

Both files were recovered privately and hashed directly from their original bytes; manifest facts were parsed from each APK's binary AndroidManifest.xml.

| Property | v207 (before) | v212 (after) |
|---|---|---|
| Version name | 2.0.7.2602021411 | 17.0.000.212.2610221711 |
| Min / target SDK | 29 / 36 | 29 / 37 |
| APK bytes | 23,331,963 | 16,939,943 |
| ZIP-contained DEX files | 5 | 4 |
| Defined DEX classes (summed) | 38,022 | 29,068 |
| Direct SensorManager.registerListener invokes | 11 | 6 |
| Direct SensorManager.unregisterListener invokes | 9 | 4 |

APK size fell by 6,392,020 bytes (27.4%); summed DEX class count fell by 8,954 (23.5%). Registration invoke count fell by five (45.5%). These are static code counts, not counts of runtime accesses or privacy risk.

SHA-256:
- v207: `7bebfaf8dad61742a96978a8254478925cb536d165bb2157d940c7d9e0b383a7`
- v212: `04725735c663e1ca913cbf29baceab5a1ce41af7de4de391924beb60f3bf734a`

The v207 APK contains `assets/audience_network.dex` (5,017,908 bytes; 3,235 defined classes; SHA-256 `07fef7ea41d84ccf44ef2e2a6de8d23e3d3dd5920c87979a1d501a9cb6272496`). That entry is absent in v212; total Meta ad namespace definitions across all v207 DEX files were 3,377.

Full reproducible results: [APK analysis](apk_analysis.json), [manifest facts](manifest_facts.json), [SDK namespace counts](sdk_namespace_counts.csv), [v207 invoke sites](v207_sensor_calls.tsv), [v212 invoke sites](v212_sensor_calls.tsv).

## Runtime evidence (v207)

The recovered long log begins on 13 December 2026 at 21:51:04 +0100, includes 208 heartbeats, and ends with the last heartbeat on 14 December at 02:01:21 +0100: a liveness interval of 4 h 10 m 17 s. It then contains a termination/stop marker and an experiment-ended marker at 12:06:54. The latter is not a reboot timestamp. The shorter recovered log is an exact prefix of the longer original, not an independent experiment.

The log records 12 change snapshots, all with the app in process state 17 (`CACHED_ACTIVITY_CLIENT`). Across those snapshots:
- 1,151 registration-history rows including repeated observations, 102 distinct rows after deduplicating identical normalised event records.
- 26 successful-looking add/registration rows and 25 remove/unregistration rows per sensor, for the accelerometer (`acc_icm42607`) and gyroscope (`gyro_icm42607`).
- All additions show requested sampling period 200,000 µs (nominal 5 Hz), batching period zero, and status OK. This is a requested interval, not a measured delivered sample rate.
- Historical addition rows span 19:28:56–21:39:17 on the evening of 13 December, with roughly five-minute spacing (and some longer gaps). These are history rows already present in the initial 21:51 snapshot. This is not evidence that new registrations continued all night or that the scheduler itself was located.
- All 24 captured connection rows have zero cache and `has sensor access: false`. Historical registration success and a connection having active sensor access are different observations.

See [redacted runtime log](overnight-redacted.log) and [runtime summary](runtime-summary.json). The original identifier-bearing lines were normalised via a strict allowlist: local process/UID/handle numbers removed, target class, model, event times, sensor names, status, sampling/batching period and access flags kept. All recognised rows are retained, including duplicates. The original private files are not included.

## Reboot evidence and interpretation

Owner-reported post-reboot terminal diagnostics recovered from the original discussion:
- `ro.boot.bootreason` and `sys.boot.reason`: `reboot,ota`
- Boot history contained `reboot,ota,1797210205`; if interpreted as Unix seconds, 14 December 02:03:25 +0100. Other prior narrative estimates were around 02:02; do not infer a precise reboot instant from these differing observations.
- `/proc/uptime`: 37693.40 seconds; displayed uptime approximately 10 h 28 m; boot count 5.
- Reported post-OTA build MyOS16.0.6_Z2571N_AS, security patch 2026-10-05.

These are a recovered conversation summary of user-reported values, not a recovered raw boot-property log. The last heartbeat itself is verified in the original runtime file. The logger stopping and SDK change occurred in close temporal association with the reported OTA. No evidence establishes intervention by the OEM in response to analysis. See the separate [firmware reboot investigation](../../firmware/reboot-and-preloads.md).

## SDK comparison

Counts below are defined class descriptors within the named namespace, not references or network connections. Prefixes can overlap; absence means zero definitions under that prefix in these APKs, not proof no equivalent code exists elsewhere.

| SDK / marker | Namespace | v207 | v212 |
|---|---|---:|---:|
| Meta Audience Network | com/facebook/ads | 3377 | 0 |
| TopOn / AnyThink | com/anythink | 4591 | 0 |
| InMobi | com/inmobi | 877 | 0 |
| Vungle | com/vungle | 742 | 0 |
| AppNext | com/appnext | 570 | 0 |
| Tramini | com/tramini | 89 | 0 |
| Google Ads (old internal) | com/google/android/gms/internal/ads | 5856 | 0 |
| Google Ads (new) | ads_mobile_sdk | 0 | 4570 |
| ByteDance | com/bytedance | 3393 | 3374 |
| Pangle-associated | com/pgl | 85 | 84 |
| Firebase | com/google/firebase | 225 | 327 |

Google Ads metadata changed from play-services-ads 24.4.0 to ads-mobile-sdk 1.2.0 (different artefact/version scheme, not directly numerically comparable). Firebase Analytics 20.1.2 → 21.5.1; User Messaging Platform 3.2.0 → 4.0.0; Ads Identifier remains 18.2.0.

## Method-level observations

Offsets below are DEX code-unit offsets within the method. The recovered disassemblies were privately reviewed; the public tables are regenerated directly from APK definitions/invokes, and contain no extracted implementation code.

- v207 Meta `T5.A0B` in `assets/audience_network.dex`: `getDefaultSensor` offsets 0x2b and 0x38 with type IDs 1 (accelerometer) and 4 (gyroscope); `registerListener` offsets 0x55 and 0x6d. `T5.A06/A07` unregister listeners. The recovered analysis found axis-key strings for accelerometer and rotation and references to Meta network endpoints. Static string presence and network code are not proof those values were sent.
- v212 `ads_mobile_sdk/lq0.b` and `my2.b` use gyro (4) and accelerometer (1) respectively in gated Ad Inspector flick/shake gesture paths. Their listener invocation offsets are 0x6f and 0x70. This is a feature-specific static code path, not demonstrated continuous monitoring.
- v212 `com/pgl/ssdk/ak.c` selects sensor types 1, 2 and 4 (accelerometer, magnetic field and gyroscope) at 0x16, 0x1d and 0x24; `ak.d` registers listeners at 0x17, 0x1f and 0x26. The older corresponding class is `com/pgl/ssdk/j0`. Actual post-update use is untested.
- One more register call is present in v212 `f1/a$e.e`; attribution is not established by its obfuscated name. The six v212 registration sites are therefore two Google gesture, three Pangle-associated and one unresolved.
- v212 introduces `res/vd.json`, with privacy-policy metadata (625 bytes; SHA-256 in the reproducible analysis). It also includes `com.zte.mifavor.miboard.utils.PrivacyLogHelper` and related record/action classes absent by name in v207; the recovered disassembly shows actions ACCEPT, REJECT, CANCEL, EXPIRE and an app-specific external-files record path. This shows implementation presence, not successful consent enforcement or a proven privacy improvement.
- Manifest comparison confirms removal of five content provider declarations (Meta, Google MobileAdsInitProvider, Picasso, Tramini, Vungle), addition of requested READ_BASIC_PHONE_STATE, and removal of requested RECEIVE_BOOT_COMPLETED. The recovered package-manager comparison reported READ_BASIC_PHONE_STATE granted on the updated device; grant state is not a manifest fact and raw post-OTA package dump was not separately recovered. Both APK manifests retain INTERNET and privileged reboot permission; a permission declaration alone does not prove use.

## Reproduction

Use only APKs extracted from a device you control or have permission to analyse. Do not fetch or install an untrusted older APK. On an authorised ADB connection, retain APKs and dumps privately:

```sh
adb shell pm path com.zte.mifavor.globalzboard
adb shell dumpsys package com.zte.mifavor.globalzboard > package-private.txt
adb shell dumpsys sensorservice > sensors-private.txt
adb shell getprop ro.boot.bootreason
adb shell getprop sys.boot.reason
adb shell cat /proc/uptime
adb shell settings get global boot_count
# Use adb pull with the APK path reported by pm path; preserve each version separately.
```

From repository root, Python 3.10+ standard library:

```sh
python tools/zboard/scan_dex.py OLD.apk NEW.apk --out reproduced
python tools/zboard/manifest_facts.py OLD.apk NEW.apk > reproduced/manifest_facts.json
python tools/zboard/redact_runtime.py monitor-private.log reproduced/overnight-redacted.log > reproduced/runtime-summary.json
```

The DEX scan inspects every ZIP entry ending in .dex, counts defined classes and walks standard Dalvik instructions, including payloads, to locate direct invocations. It is not a general-purpose decompiler, does not exhaustively support every possible DEX variant, and does not resolve reflection or native calls. For independent method review, use an offline DEX disassembler (e.g. baksmali or JADX) against the hash-verified input and inspect the named methods and offsets. Keep extracted implementation private.

The [follow-up Android Access Monitor](../../../tools/android-access-monitor/README.md) is a recovered first-party Python tool, suitable for authorised external-host observations across reboots. It is not the original shell logger that produced the attached text log. Its parser tests pass but on-device validation remains pending; use positive controls and private raw diagnostics to detect parser gaps.

## Evidence inventory, recovery and limitations

See [evidence inventory](evidence-inventory.md) for private-source identities and missing artefacts. The current public report reconstructs and independently reproduces the binary results; it is not a verbatim transcript. No vendor APK, extracted DEX, source code, full private package dump, accounts, device serials, local process IDs or credentials are published.

This is single-device, two-version observational research. It cannot determine whether code was removed due to commercial, engineering, privacy, regulatory or other reasons. Neither runtime delivery of sensor data nor outbound transmission was verified, and there is no controlled post-OTA runtime comparison. Further work should use positive controls, repeated observations, version-pinned hashes, boot metadata and network evidence with timestamps, not assumptions.
