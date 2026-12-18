# ADB Workbench

ADB Workbench is a local browser app for collecting APKs and Android diagnostics. It runs on your computer or in Termux and uses your existing ADB authorisation.

## Start

Install Python 3.10+ and Android Platform Tools. In Termux, install `python` and `android-tools` with `pkg`. Connect via USB debugging or use ADB’s existing `pair` and `connect` commands for Android wireless debugging. Check that `adb devices -l` sees your target as `device`. In Termux, you can run ADB against the same phone through Android’s Wireless debugging feature.

```sh
python workbench.py
```

Open the printed address in your browser. The default is `http://127.0.0.1:8765`. Captures go to `~/ADB-Workbench` by default. The dashboard can also download the latest capture as a ZIP. In Termux, you can choose a shared-storage folder using `termux-setup-storage` and `--output ~/storage/downloads/ADB-Workbench`. Shared storage may be accessible to other apps granted storage access.

Start with your Network Lab dashboard base URL to load the live Tools and compiler menus and enable the existing VPS JADX queue. The host running Workbench needs its normal Network Lab VPN access. Workbench uses the existing session and CSRF endpoint plus the existing upload, status and result endpoints.

```sh
python workbench.py --vps https://your-network-lab-dashboard --output ~/ADB-Workbench
```

Local JADX is available when `jadx` is on `PATH` or passed via `--jadx`. Android SDK Build Tools supply optional `aapt` and `apksigner` metadata. Both can also be specified by path with `--aapt` and `--apksigner`. No Python packages are required.

## What it captures

- Select a device, filter installed packages by name or by system/user status, and extract selected packages in one batch. The output preserves base and split APKs with SHA-256, size, native ABIs and DEX entries. Package-manager details include version, SDK levels and install/update times where Android reports them. The optional Build Tools add APK badging, declared permissions and signer certificate details.
- Select VPS or local JADX to decompile each extracted APK. VPS results are downloaded beside the extracted APKs, and the report records the queue job IDs. Partial results and per-file failures remain identifiable in the report. The VPS receives APK files only when VPS decompilation is selected.
- Collect a full Android bug report or choose specific diagnostics groups. The groups collect build properties, uptime, previous-boot logs, DropBox summaries, battery history, package events and sensor, camera and microphone snapshots. Android may restrict or truncate these sources. The results preserve raw diagnostic output and can contain device identifiers and activity history.
- The VPS panel shows every tool exposed to the client by the Network Lab launcher and compiler menu, alphabetical by display name. Tools requiring their own forms open in Network Lab.

Each capture keeps one directory per package. APK files are written directly
into that package directory using the basename reported by Android, for
example `com.example.app/base.apk` and
`com.example.app/split_config.de.apk`; metadata and decompiler output remain
alongside them. This avoids an unnecessary `apk/` level while keeping generic
split names such as `base.apk` unambiguous.

The app binds to loopback. Keep the output directory outside your app repository. Archive reviewed decompilation outputs separately if you choose to use a private research repository.
