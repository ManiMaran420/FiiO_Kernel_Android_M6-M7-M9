# M6 target

Verified from official OTA 1.0.4: Android 7.0, device smdk7270, product m6, 32-bit ARM userspace, kernel 3.18.14-user-g70eb6b8-dirty (GCC 4.9). The stock DTB identifies itself as Exynos 7570 SMDK board with root compatible samsung,exynos7570 / samsung,exynos4210. This is the actual vendor board data; do not infer a different physical SoC from the shared BSP naming. Use the actual DTB as the baseline, not a Gear DTS.

Stock system is 1,048,576,000 bytes (1000 MiB) reconstructed EXT4. Stock ro.config.low_ram is already true. Original audio HAL is audio.primary.smdk7270.so; graphics use gralloc.exynos5.so and hwcomposer.exynos5.so. See stock.lock.json for verified values. The matching original source commit is not yet established.

Preserve stock bootloader, DTB, proprietary audio/GPU/radio HALs and thermal management. Recover stock kernel configuration and confirm device runtime, partition map and restore procedure before building flash images. Do not change eMMC partitioning, DRAM initialization or RPMB.

## Android build sequence

1. Stock-derived Android 7 system with native DOT Launcher, measure memory and playback; preserve stock libraries and services until their dependencies are checked.
2. Use 32-bit ARM userspace; verify kernel architecture independently. Establish exact stock kernel config and source compatibility with the pinned 3.18.14 BSP.
3. Build a minimal source-based AOSP 8.1 target only after validating the legacy audio, gralloc, composer, radio/SELinux compatibility and boot requirements. No Google services or heavyweight bundled apps by default.
4. Evaluate newer Android only after the hardware and memory gates pass. Android 16 is not a supported M6 build target at present.
5. Produce a flashable package only after recovery/signature and device tests. An APK or rebuilt stock read-only image is not a custom firmware.
