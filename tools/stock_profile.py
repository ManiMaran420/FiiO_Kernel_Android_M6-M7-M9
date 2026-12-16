#!/usr/bin/env python3
"""Read stock OTA layout and legacy boot header without executing or flashing anything."""
import argparse
import json
import struct
import zipfile
from pathlib import Path
from inspect_ota import inspect

def boot_header(data):
    if len(data) < 608 or data[:8] != b"ANDROID!":
        return {"recognized": False}
    kernel, kaddr, ramdisk, raddr, second, saddr, tags, page, dt, unused = struct.unpack_from("<10I", data, 8)
    if page < 512 or page > 65536 or page & (page - 1):
        return {"recognized": False, "reason": "unexpected legacy page size"}
    align = lambda n: (n + page - 1) // page * page
    return {"recognized": True, "format": "legacy Android boot header (interpretation provisional)",
            "kernel_bytes": kernel, "ramdisk_bytes": ramdisk, "second_bytes": second,
            "page_bytes": page, "legacy_dt_bytes_or_header_version": dt,
            "kernel_offset": page, "ramdisk_offset": page + align(kernel),
            "board": data[48:64].split(b"\0", 1)[0].decode("ascii", "replace"),
            "cmdline": data[64:576].split(b"\0", 1)[0].decode("ascii", "replace")}

def profile(path):
    report = inspect(path)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        report["boot_headers"] = {}
        for name in sorted(names):
            if name.rsplit("/", 1)[-1] in ("boot.img", "recovery.img"):
                with z.open(name) as stream:
                    report["boot_headers"][name] = boot_header(stream.read(1632))
        report["metadata"] = {}
        for name in ("META-INF/com/android/metadata", "META-INF/com/google/android/updater-script", "system/build.prop", "build.prop"):
            if name in names:
                with z.open(name) as stream:
                    raw = stream.read(256 * 1024 + 1)
                if len(raw) <= 256 * 1024:
                    report["metadata"][name] = raw.decode("utf-8", "replace")
        report["system_format"] = ("block OTA" if any(n.endswith("system.transfer.list") for n in names)
                                   else "image" if any(n.endswith("system.img") for n in names)
                                   else "file OTA" if any(n.startswith("system/") for n in names)
                                   else "unknown")
        report["hal_candidates"] = sorted(n for n in names if "/hw/" in n or "/etc/audio" in n or "/etc/mixer" in n)
        report["note"] = "Read-only profile; OTA signature, hardware ABI, and flashability are not verified."
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ota", type=Path)
    print(json.dumps(profile(p.parse_args().ota), indent=2))
