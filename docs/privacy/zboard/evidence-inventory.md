# Source recovery and chain of evidence

## Recovered privately

These source artefacts were recovered from the investigator's saved files; proprietary material is intentionally not redistributed. The recorded SHA-256 values identify the original files, not their public redacted derivatives.

| Private source filename | SHA-256 / scope |
|---|---|
| ZBoard_Global.apk | 7bebfaf8dad61742a96978a8254478925cb536d165bb2157d940c7d9e0b383a7 |
| ZBoard_Global(1).apk | 04725735c663e1ca913cbf29baceab5a1ce41af7de4de391924beb60f3bf734a |
| ZBoard_v207_v212_diff.zip | 161c8c0cb180c957434618e12c47241926d19d333572800fb32cb95edcd43bec |
| ZBoard_gyro_evidence.txt | 8d894f74491482f9d89a30c9febd292d5354693db651ae9e65247862f9637a88 (duplicate file with (1) suffix has same hash) |
| monitor(1).log | 7be66768a9e5bc7e1d1d7b62628308454077f8623442993f0916a1644c547bb8 |
| monitor.log | dfd9a22bf1c86cddbcc41e24d277a102c6858a121387b918ba14b28d8013f628 (exact prefix of long log) |
| android-access-monitor.zip | 558b75c383bde3fca88651d55203708d4a76835e2cd9a80cce05a158a7ff7fb0 |
| package.txt | Read from saved text, pre-OTA package metadata; local byte hash not calculated |

The comparison archive contains ZIP-entry hashes, class descriptor lists/diffs, package-manager raw and semantic diffs, SDK metadata, selected DEX disassembly and invoke-site TSVs, along with a first-party DEX scanner. The public scanner is adapted from that recovered scanner: added CLI, JSON/CSV/TSV output, full original namespace list and input validation, without redistributing vendor disassembly. On 18 December, both APKs were rescanned and the namespace CSV and both invoke-site TSVs matched the archived tables cell-for-cell. Manifest facts were also independently extracted.

The later monitor archive contains monitor.py, README, test fixtures and ignore rules. Its public copy clears the private default app allowlist and substitutes synthetic IDs in the tests. The two recovered parser tests passed. The redactor and manifest extraction helper are new first-party scripts, not claimed to be the original investigation source.

## Not recovered as independent primary artefacts

- Exact original overnight shell logger source / launcher command and polling configuration. The later Python access monitor is available, but differs from the original logger. Heartbeats establish liveness, not exact sampling interval.
- Full original terminal transcript of the post-OTA boot properties and uptime, or a separately saved boot log for this particular reboot. Recovered conversation context provides a summary of the owner-reported values, marked accordingly in the report.
- Standalone raw post-update package-manager dump (a raw comparison diff is present in the archived ZIP, and both binary manifests were independently parsed).
- Sensor sample delivery, network payloads or packet captures tying the sensor data to a recipient; no such evidence was established by this experiment.
- Controlled v212 runtime observation or independent reproduction on another device/firmware.

Do not mistake these gaps for a failure to recover the two APKs, logs or binary comparison. Maintain the private original files and any further terminal evidence before deleting the original discussion if exact experimental provenance is required. Public evidence is deliberately redacted and does not replace a private raw archive.
