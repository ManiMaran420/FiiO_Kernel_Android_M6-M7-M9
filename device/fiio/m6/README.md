# M6 target
Exynos 7270 dual Cortex-A53, 768 MB RAM, 4 GB flash, ES9018Q2C DAC, 480 x 800 display. Actual stock kernel version and userspace ABI must be verified; FiiO's public 4.4.13 tree is missing a dedicated 7270 target. Gear BSP contains smdk7270_defconfig and exynos7270.dtsi, but is not a flashable M6 kernel. GabagoolOS provides reference hardware integration, not Android firmware.

Preserve stock bootloader, DTB, proprietary audio/GPU/radio HALs and thermal management. Recover stock configuration, DTB, boot image layout, partition map and restore procedure before building flash images. Do not change eMMC partitioning, DRAM initialization or RPMB.
