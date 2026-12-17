# Preload static review — Z2571N

This investigation complements [overnight reboots and preloads](reboot-and-preloads.md). Four APKs were reviewed using partial JADX outputs and static evidence. The review does not establish a causal link to reboots.

| Package | APK | Preliminary assessment |
|---|---|---|
| com.zte.onemorething | OneMoreThing.apk | Investigate optional voice and capture features |
| com.zte.heartyservice.strategy | StrategyProvider_stockplus.apk | Retain pending dependency checks |
| com.zoem.rt | NextAppCommon.apk | Check launcher dependencies |
| com.zte.gamecenter | ZTEGameCenter_abroad.apk | OEM game store, check dependencies |
| com.zte.zapphub | ZTEStore_abroad.apk | Analysis failed, insufficient evidence |

## OneMoreThing

The manifest declares sensitive audio, screen projection and privileged settings permissions. ZTE-specific audio utilities reference AudioRecord. The inventory lists audio recording, media capture and Sentry Mode services. Determine their invocation and dependencies before disabling.

## StrategyProvider

The locally inspected RegInfoUploadService constructs a payload containing an encrypted device ID, registration ID, package name and timestamp. PackageChangeReceiver references cloud strategy endpoints. Cross-user permissions and boot receivers warrant dependency checks. Network transmission was not observed directly.

## NextAppCommon

Static evidence contains AppNext components, location references, Crashlytics references and privileged installation permissions. Check launcher integration before changing its state.

## Game Center

The inventory lists privileged package installation and deletion permissions and advertising identifiers. Evidence attribution is inferred from namespace and inventory.

## Limitations and next steps

Partial decompilation may omit code. Permissions and API references alone cannot establish runtime behaviour. Check shared UIDs, exported components, callers and runtime dependencies before reversible per-user disable tests. Keep OTA support intact. No removal was performed.

Vendor APKs, decompiled source, raw logs and personal device identifiers are excluded from this repository.
