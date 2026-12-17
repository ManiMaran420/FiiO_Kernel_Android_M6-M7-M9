# Complete DOT OS recovery update candidate

DOT OS v0.4 packages the entire validated 1000 MiB Android system image as a version 4 full block OTA, using the original FiiO recovery updater binary. The only writable partition in the updater script is system. It requires the exact M6 product/board identity and retains installed FW1.0.4 bootloader, kernel, DTB, ramdisk, LDFW, recovery, and user data. It is not a blank-eMMC recovery image.

The stock firmware's whole-file signature verifies; its embedded recovery RSA public modulus and OTA certificate match AOSP's public Android 7 test key. The original boot ramdisk system fstab entry does not include verify. This is not a device boot or runtime verification. Public test keys are not secure production keys. No recovery checks are disabled.

The GitHub workflow only builds the experimental OTA when the maintainer explicitly opts in through workflow_dispatch. Regular builds do not generate test-key OTAs. Experimental packaging verifies the signature and full system payload roundtrip. Since the repository is public it distributes only the builder, compiled launcher, and report rather than republishing FiiO's proprietary binary system. Build the actual ZIP locally on Linux/WSL:
```sh
sudo apt-get install -y python3 curl e2fsprogs openssl signapk
sha256sum -c SHA256SUMS
bash tools/fetch_stock.sh stock.zip
python3 tools/build_dot_system.py stock.zip DOTLauncher.apk build-dot
python3 tools/package_firmware.py stock.zip build-dot firmware --allow-insecure-test-key
```
The resulting firmware/DOT-OS-M6-v0.4-TESTKEY-UNTESTED.zip is a signed full-system recovery candidate. Do not assert flashability until the real device's recovery identity, partition geometry, exact stock restoration path, and boot/audio checks are established. Keep the official stock update independently as recovery material. Never flash the M6 to the M7/M9.
