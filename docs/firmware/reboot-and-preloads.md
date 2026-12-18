# Overnight reboots and preloaded applications

Device: Nubia Z2571N (Android 16). Observation dates: 14–15 December 2026.

## New evidence: 18 December 2026

A later reboot-context capture found an additional unexpected reboot classified as `reboot,userrequested`, without a kernel panic, watchdog reset, modem failure or fatal `gpsd` entry in the available context. The detailed evidence is published in [unexpected-reboot-2026-12-18.md](unexpected-reboot-2026-12-18.md).

This confirms an unexpected-reboot firmware bug report, but does not yet identify the component that requested the reboot. The `gpsd` service configuration and GNSS device permissions were present in the capture; no causal link to the reboot was established.


## Observations

Two overnight reboots were reported around 02:01 local time on consecutive days. Android reported `reboot,userrequested`; an OTA-related reboot was also present in boot history. Earlier shutdown-checkpoint analysis attributed reboot requests to `com.zte.zdmdaemon`. That attribution is a prior investigation result, not independently reproduced from a published checkpoint here.

PackageManager metadata collected following the second reboot showed the following:

| Package | APK directory | Installer | Recorded first install / last update |
|---|---|---|---|
| `com.zte.zapphub` | `/system/priv-app/ZTEStore_abroad` | null | 15 Dec 2026, 02:02:09 |
| `com.zte.gamecenter` | `/system/priv-app/ZTEGameCenter_abroad` | null | 15 Dec 2026, 02:02:09 |
| `com.instagram.android` | `/system/preloadapp/instagram` | null | 15 Dec 2026, 02:02:10 |
| `com.facebook.appmanager` | `/system/app/facebook-appmanager` | `com.facebook.system` | 14 Dec 2026, 02:02:46 |
| `com.facebook.services` | `/system/priv-app/facebook-services` | `com.facebook.system` | 1970 epoch-era timestamp |
| `com.facebook.system` | `/system/priv-app/facebook-installer` | `com.facebook.system` | 1970 epoch-era timestamp |

The first three timestamps match the post-reboot period closely. AppHub and Game Center appeared in an earlier package dump, so their later timestamps cannot by themselves establish that they were previously absent. Epoch-era timestamps are not reliable real-world installation dates. Null installer attribution does not prove an application was downloaded or installed by any specific process.

All six observed paths point into the system image rather than the typical user-installed APK location, `/data/app/`. The leading explanation is registration, re-registration or activation of preloaded packages during boot or firmware maintenance. A deliberate reboot to install promotional apps is **not established**. Launcher shortcuts and installed packages must be distinguished.

## Full registration timestamp clusters

A subsequent unfiltered package dump identified 15 packages with recorded first-install timestamps in the two post-reboot periods. Times below are local device times.

| Package | First-install timestamp |
|---|---|
| `com.android.uwb.resources.unisoc.overlay.m3le` | 14 Dec 02:02:45 |
| `com.google.android.overlay.devicelockcontroller` | 14 Dec 02:02:45 |
| `com.zte.datasaver` | 14 Dec 02:02:46 |
| `com.zte.fastpair` | 14 Dec 02:02:46 |
| `com.microsoftsdk.crossdeviceservicebroker` | 14 Dec 02:02:46 |
| `com.android.apps.tag` | 14 Dec 02:02:46 |
| `com.facebook.appmanager` | 14 Dec 02:02:46 |
| `com.google.android.devicelockcontroller` | 14 Dec 02:02:47 |
| `com.google.android.trichromelibrary_792213733` | 14 Dec 02:02:47 |
| `com.zte.gamecenter` | 15 Dec 02:02:09 |
| `com.zte.devicemanager.client` | 15 Dec 02:02:09 |
| `com.zte.zapphub` | 15 Dec 02:02:09 |
| `com.zte.as.music` | 15 Dec 02:02:10 |
| `com.instagram.android` | 15 Dec 02:02:10 |
| `com.zte.wrapper.link.app.sg_vdms_th` | 15 Dec 02:02:10 |

These are nine and six packages respectively, not necessarily fifteen new installations. Android 16 AOSP's [ScanPackageUtils](https://android.googlesource.com/platform/frameworks/base/+/android16-release/services/core/java/com/android/server/pm/ScanPackageUtils.java) includes first-install timestamp assignment during package scanning. The exact vendor mechanism remains unconfirmed.

## Firmware comparison

The build fingerprint recorded after the 14 December OTA matches the 15 December reading:

```
nubia/P830F01/P830F01:16/BP2A.250605.031.A3/20261026.225106:user/release-keys
```

The 15 December active slot is `_b`, and the reported boot reason is `reboot,userrequested`. The VBMeta digest is `10d35524ded4938053e53a1a90b428507fbc49b948fcfe65f4f430241abd9ee3`. Vendor and ODM partitions report Android 15 build identifiers with incremental `20261026.225107`; the system reports Android 16 with incremental `20261026.225106`.

No change in reported system firmware version between the two observations was detected. There is no previous slot or VBMeta digest available for comparison, so an identical firmware image cannot be conclusively established. The different package timestamp clusters warrant investigation of post-update maintenance, package scanning and activation, but do not establish deliberate rebooting to promote apps.

## Reboot mechanisms

The package dump confirms a registered `com.zte.powersavemode.ACTION_AUTO_RESTART_FIRED` receiver and a non-exported `ScheduledRestartActivity`. The latter cannot be launched from the ordinary ADB shell UID. This proves a scheduled-restart feature exists, not that it triggered either reboot.

Earlier local bytecode analysis reported a ZDM maintenance window of 02:00–05:00 and a daemon reboot path specifying `userrequested`. It also identified the candidate preference keys `auto_install` and `need_do_transform_reboot`. These are working leads pending reproducible method-level review against the extracted APKs; no vendor source is redistributed.

## Decompiled daemon verification

The locally inspected JADX archive for `com.zte.zdmdaemon` (version 13.8.2607201620, code 139) confirms the following method-level findings:

- `ZdmDaemon.handleCommand(Intent)` dispatches the REBOOT operation to its no-argument `reboot()` method.
- That method invokes Android PowerManager.reboot with reason `userrequested` on ordinary devices and `fota_upgrade_reboot` on devices with the `ZTE_KIDPHONE_ENABLE` feature enabled.
- `ZteConfig.isKidPhone()` checks the vendor Feature API with a false default.
- On boot completion, the daemon starts the ZDM updater service.
- The manifest declares the system shared UID and REBOOT permission. Access to the daemon service is protected by the vendor recovery-reboot permission.

This confirms how the daemon can generate the recorded reboot reason without manual user interaction. It does not identify which upstream component requested the reboot, or why.

The PowerSaveMode archive (version 16.0.010.000.2610210947) confirms the scheduled-restart activity, receiver and action in its manifest. Its JADX run failed with a Java heap exhaustion at approximately 80% progress, so missing Java classes cannot be interpreted as absent functionality. The daemon archive is also marked partial (JADX exit code 3, one reported error), although the relevant reboot methods are present. The main updater APK still requires a successful decompilation before the upstream scheduling logic can be independently verified.

## Next steps

1. Capture build fingerprint, incremental version, boot reason and package metadata before and after the next reboot.
2. Determine whether package version codes, APK paths and per-user installation/enabled state changed.
3. Inspect the daemon, firmware updater and power-management APKs locally to reproduce the reboot call chain and determine when maintenance flags are cleared.
4. Investigate AppHub, Game Center, the Meta installer/app manager/services and launcher promotional shortcuts, separating observed behaviour from hypotheses.
5. Establish any actual outbound data transfers or unsolicited installation behaviour using controlled, device-owner-authorised observation. Package names and permission lists alone are not evidence of telemetry.

Keep OTA support intact during evidence collection. No disabling of system components is required for this investigation.

## Evidence boundary

The package table is transcribed from observed ADB `pm list packages -i` and `dumpsys package` output. Earlier bug-report and static-analysis results are identified as such because the original raw evidence is not published here. No claim is made that bloatware caused the reboot, that any specific remote server instructed the device, or that personal information was transmitted.
