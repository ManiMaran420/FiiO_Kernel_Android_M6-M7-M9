#!/usr/bin/env python3
"""Inventory actual pinned SoC reference drivers; no binaries are built or flashed."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "soc_7270": r"7270",
    "device_tree": r"\.dts(i)?$",
    "emmc": r"(^drivers/mmc/|dw_mmc|mshc)",
    "audio": r"(^sound/soc/|es9018)",
    "gpu": r"(mali|gpu)",
    "display": r"(^drivers/video/|decon|dsim)",
    "memory": r"(zram|lowmemorykiller|ion/|memblock)",
    "android_ipc": r"binder|ashmem",
    "radio": r"(scsc|wlan|bluetooth)",
    "thermal": r"(thermal|cpufreq)",
}
def audit(source):
    paths = subprocess.check_output(["git", "-C", str(source), "ls-files"], text=True).splitlines()
    result = {"commit": subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()}
    result["groups"] = {name: {"count": len(matches), "paths": matches} for name, pattern in GROUPS.items()
                        for matches in [[p for p in paths if re.search(pattern, p, re.I)]]}
    result["has_7270_config"] = any(p.endswith("/smdk7270_defconfig") for p in paths)
    result["has_7270_dtsi"] = any(p.endswith("/exynos7270.dtsi") for p in paths)
    return result

if __name__ == "__main__":
    report = {name: audit(ROOT / ".sources" / name) for name in ("fiio-reference", "exynos7270-android")}
    if not all(report["exynos7270-android"][key] for key in ("has_7270_config", "has_7270_dtsi")):
        raise SystemExit("Pinned Exynos 7270 BSP is missing expected sources")
    print(json.dumps(report, indent=2))
