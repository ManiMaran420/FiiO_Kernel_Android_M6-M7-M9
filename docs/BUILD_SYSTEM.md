# DOT OS M6 v0.3 — stock-derived Android build

This is an experimental stock Android 7.0 system image with the compiled native DOT Launcher added under /system/app. The original home app remains as fallback. A conservative RAM-250 ART profile is applied; no system services are disabled, no boot components are altered, no Google services are added, and the original audio, GPU and framework libraries are preserved. The stock ROM already has low-RAM mode enabled. Actual speed and sound quality require device testing.

The public repository publishes the compiled launcher, build scripts and a verification report, not a copy of FiiO's proprietary stock system image. Reproduce the full image locally from the official OTA with the verified hash.

On Linux or WSL, install python3, curl, e2fsprogs and optionally device-tree-compiler. After extracting the CI artifact:
```sh
sha256sum -c SHA256SUMS
bash tools/fetch_stock.sh stock.zip
python3 tools/build_dot_system.py stock.zip DOTLauncher.apk build-dot
```
If you already have the official 1.0.4 ZIP, use its path instead of downloading. The image is at build-dot/DOT-M6-system.UNTESTED.img and the report at build-dot/build-report.json. No root required. A verified ZIP hash and offline EXT4 checks are not a boot or signature test.

**Do not flash the image.** The recovery signing/verified boot requirements, exact writable partition layout and device recovery path have not been verified. This is not a source build of the Android framework and not Android 8+. The stock kernel, DTB, ramdisk and recovery are recovered separately, not rebuilt. No OTA updater script or bootloader write is supplied.

For a reversible device test first install DOTLauncher.apk with ADB (or the device installer) and select DOT Launcher as Home if supported. Keep the original Home app enabled. Uninstall the test APK to revert. Measure memory, audio playback, Bluetooth/USB DAC, suspend, charging and UI responsiveness before any firmware installation.

See RAM_250.md for the 250 MiB idle target, measurements and optional cached-process controller.
