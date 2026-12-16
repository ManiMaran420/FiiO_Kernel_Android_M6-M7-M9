# Stock Android integration gate

DOT OS v0.1 uses stock FW 1.0.4 (Android 7) as its hardware compatibility base. The official download link is published at https://forum.fiio.com/phoneNote/showNoteContent.do?id=202105171712474610816 (review FiiO's license terms there). CI inspects the package in a temporary workspace; it does not redistribute the firmware binaries.

Run locally:
```sh
python3 tools/sync_sources.py --only fiio-reference --only exynos7270-android
python3 tools/audit_bsp.py > bsp-report.json
python3 tools/stock_profile.py /path/to/m6-ota-1.0.4.zip > stock-profile.json
```

Use the reported boot format, OTA layout and real device diagnostics to establish the build target. Do not copy Gear board data into M6. A boot header alone does not establish a restorable boot image. Do not modify the kernel, bootloader, radio, DAC, partition map, or verified boot until the matching files and recovery method have been verified.

The launcher builds independently, with minSdk 24 to run on original Android. Android 8.1 is an experimental second target after the stock audio and memory tests pass. No Android 8–16 compatibility is asserted.

## Verified OTA format
The official archive SHA-256 is `18aade002af1f2822c27fa3d55a76b980e628a864aceb0ada4c52b8977fece9c`. Its metadata identifies Android 7.0 / NRD90M / m6 / smdk7270. It uses separate kernel, dtb, ramdisk and recovery partitions, and a full block OTA system payload. Stock system reconstruction is read-only and refuses a different archive hash or incremental updates. Run `python3 tools/reconstruct_stock.py stock.zip stock-extracted > stock-device-report.json` with debugfs and optionally dtc installed. The extracted binaries stay local; only metadata is published in CI.
