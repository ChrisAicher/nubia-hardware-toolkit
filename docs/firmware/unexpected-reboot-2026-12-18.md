# Unexpected reboot evidence — 18 December 2026

## Status

**Bug found:** the Nubia Z2571N experienced an unexpected reboot path that was recorded as `reboot,userrequested`, although no intentional user-triggered reboot was identified in the captured context.

The evidence does **not** establish that `gpsd`, the modem, or a kernel panic caused the reboot.

## Device and firmware

- Device: Nubia Z2571N / platform `ums9632_1h10`
- Build: `nubia/P830F01/P830F01:16/BP2A.250605.031.A3/20261026.225106:user/release-keys`
- Kernel: `6.6.118-android15-8-ge6d21220be73-ab15042318-4k`
- Radio: `5G_MODEM_V2_24A_W25.35.2_P9|ums9632_modem`
- Observation date: 18 December 2026

## Captured evidence

The previous-kernel log contained:

```text
sysrq: Kill All Tasks
sysrq: Changing Loglevel
reboot: Restarting system with command 'userrequested'
Last boot reason: reboot,userrequested
```

A second captured boot contained:

```text
reboot: Restarting system with command ''
Last boot reason: reboot
```

No kernel panic, watchdog reset, modem failure, or fatal `gpsd` entry appeared in the supplied reboot context.

The boot-time `sprd_aphang` messages occurred during Native Hang Detect startup and are not, by themselves, evidence of a detected system hang.

## Relevant service configuration

The vendor init script defines:

```text
service gpsd /vendor/bin/gpsd
    class core
    user system
    group gps system shell inet net_raw wifi
```

GNSS control nodes are owned by `system:system` with restricted permissions. This confirms the GNSS daemon and control interface are present, but does not connect them to the reboot.

## Assessment

This is a reproducible investigation finding and a valid firmware bug report:

- **Observed:** device rebooted and the previous boot was classified as `userrequested`.
- **Observed:** no crash signature explains the reboot in the available kernel/dropbox context.
- **Not established:** which component requested the reboot.
- **Not established:** whether the reboot was caused by ZDM, OTA maintenance, scheduled restart, power management, or another vendor component.
- **Not implicated by this capture:** `gpsd`, modem crash, kernel panic, or watchdog reset.

The earlier `gpsd` tombstone remains a separate historical fault and should not be merged with this reboot incident without new correlation evidence.

## Follow-up

- Capture `/sys/fs/pstore/` after the next unexpected reboot.
- Preserve full pre-reboot logcat and boot-reason properties.
- Correlate the reboot timestamp with ZDM, OTA, scheduled-restart and power-management logs.
- Compare package, slot and firmware metadata before and after the event.
