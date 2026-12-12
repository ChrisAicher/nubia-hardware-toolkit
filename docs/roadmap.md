# Development roadmap

## Milestone 1: native proof of concept

Build a small Android application with a foreground event logger, explicit LED preview/start/stop actions, and clear errors. The ordinary-UID PyDroid subprocess test has already succeeded for LED preview. Use `/system/bin/service` as the initial LED backend, then investigate direct in-process Binder access independently. Attempt the vendor trigger service through the app's own process. Test hidden API availability and Binder access separately; absence of an explicit permission check does not imply that SELinux or service-manager policy permits access. Test normal KeyEvent and accessibility delivery before attempting the vendor callback. Do not claim success based on shell privileges.

Acceptance criteria: visible LED result and F7/F8 events recorded under the app UID; report each feature independently. If successful, repeat with ADB disconnected and Shizuku stopped, then after a reboot. If blocked, record the exact exception and investigate supported persistent permissions. Shizuku is an optional fallback only if independently accepted.

## Milestone 2: effect exploration

Implement a catalogue with supported, untested and rejected states. Test each non-standard effect individually, provide an immediate stop control, and document its visible behaviour. Investigate driver colours, brightness, audio-reactive control and custom sequences. Avoid persistent settings changes unless necessary; back up and restore exact values when required.

## Milestone 3: toolkit application

Add colour controls, effect selection, configurable trigger actions and timing-based gesture recognition. Keep vendor-specific backends separate from UI and gesture logic. Detect firmware differences at runtime. Add tests for configuration formatting, input event handling and failure states. Establish reproducible GitHub Actions APK builds after the native implementation is available.

## Milestone 4: publication

Publish independently written documentation and original source only. Select an open-source licence, document tested device/firmware combinations, and distinguish verified behaviour from reverse-engineered candidates. No vendor firmware, credentials or private logs in Git history.
