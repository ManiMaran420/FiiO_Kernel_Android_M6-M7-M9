# DOT OS milestones
## 0.1 — Stock-compatible
- [x] Preserve original source; pin reference trees.
- [ ] Obtain stock OTA inventory, running kernel version, ABI, DTB, partition layout, kernel config and recovery instructions.
- [ ] Compile/test DOT Launcher on FW 1.0.4.
- [ ] Measure MemAvailable, PSS, idle CPU, UI latency, audio baseline.
## 0.2 — Low resource policy
- [ ] Audit package and service dependencies; remove only optional services with rollback.
- [ ] Event-driven policy using Android ActivityManager and supported kernel interfaces.
- [ ] Protect active playback, audio focus, streaming, suspend and thermal controls.
- [ ] Test ZRAM 128/256 MiB only when kernel supports it.
## 0.3 — Kernel reproduction
- [ ] Compare stock DTB and configuration against smdk7270.
- [ ] Recover M6 DAC, display, GPU, eMMC, USB and SCSC radio interfaces.
- [ ] Rebuild and test kernel only after recovery path is verified.
## 1.0 — Validated firmware
- [ ] Repack stock-derived firmware; check signatures and partition sizes.
- [ ] Test gapless and hi-res playback, USB DAC, BT, charging, screen-off, thermal and rollback.
## Next — AOSP
- [ ] Android 8.1 low-RAM feasibility and HAL/ABI compatibility.
- [ ] Android 9/10 only if hardware, memory, storage and security gates pass.
