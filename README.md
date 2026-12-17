# DOT OS — FiiO M6
Audio-first custom Android development for Exynos 7270, 768 MB RAM and 4 GB flash. No memory upgrade required.

**Status: experimental stock-derived system build, not flashable firmware.** First preserve the working stock Android 7.0 / FW 1.0.4 kernel, DTB, bootloader and audio HAL, build the native launcher, and measure performance. Android 8.1+ is a separate experimental port. Never flash Gear S3 or Exynos 7872 binaries onto the M6.

The original kernel remains in [archive/original-fiio-kernel](https://github.com/ManiMaran420/FiiO_Kernel_Android_M6-M7-M9/tree/archive/original-fiio-kernel).

## Build and inspect (Linux / WSL)
```sh
python3 tools/sync_sources.py --list
python3 tools/sync_sources.py --only exynos7270-android
python3 tools/sync_sources.py
python3 tools/inspect_ota.py /path/to/m6-ota-1.0.4.zip > ota-inventory.json
bash tools/collect_m6.sh > m6-diagnostics.txt
# For private, detailed audio/app diagnostics only:
# bash tools/collect_m6.sh --full > m6-private-diagnostics.txt
python3 -m unittest discover -s tests -v
```

Source trees are fetched to .sources/ at immutable revisions. The DOT Launcher is a separate native Java APK; see [build instructions](apps/DOTLauncher/README.md). GitHub Actions builds the native launcher and reconstructs and modifies the verified stock Android system image off-device. The public artifact contains a reproducible local build bundle rather than redistributed vendor binaries. See [build instructions](docs/BUILD_SYSTEM.md).

See [implementation roadmap](docs/ROADMAP.md), [M6 device notes](device/fiio/m6/README.md), [source manifest](sources.lock.json), and [third-party obligations](THIRD_PARTY.md).

## Hardware and Android integration
The integration workflow fetches the two primary pinned BSP trees and profiles FiiO's official stock OTA. See [integration gate](device/fiio/m6/integration.md). Outputs are inspection reports, not a flashable ROM.
