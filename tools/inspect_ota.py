#!/usr/bin/env python3
"""Read-only inventory: no extraction, flashing or execution."""
import argparse, hashlib, json, zipfile
from pathlib import Path
def inspect(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    with zipfile.ZipFile(path) as archive:
        files = [{"name": i.filename, "bytes": i.file_size, "compressed_bytes": i.compress_size, "crc32": f"{i.CRC:08x}"} for i in archive.infolist() if not i.is_dir()]
    candidates = [i["name"] for i in files if any(k in i["name"].lower() for k in ("boot", "kernel", "dtb", "ramdisk", "recover", "system", "vendor", "transfer", "meta-inf"))]
    return {"sha256": digest.hexdigest(), "files": files, "candidates": candidates, "note": "Filename inventory only; contents/signature not verified."}
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ota", type=Path)
    print(json.dumps(inspect(p.parse_args().ota), indent=2))
