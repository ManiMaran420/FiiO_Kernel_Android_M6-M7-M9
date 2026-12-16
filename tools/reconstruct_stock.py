#!/usr/bin/env python3
"""Reconstruct the full stock system image off-device, never write to hardware."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

BLOCK = 4096
MAX_BLOCKS = 1048576
EXPECTED = "18aade002af1f2822c27fa3d55a76b980e628a864aceb0ada4c52b8977fece9c"

def ranges(value):
    numbers = [int(x) for x in value.split(",")]
    if not numbers or numbers[0] != len(numbers)-1 or numbers[0] % 2:
        raise ValueError("Invalid block range")
    pairs = list(zip(numbers[1::2], numbers[2::2]))
    if any(not 0 <= a < b <= MAX_BLOCKS for a,b in pairs):
        raise ValueError("Block range outside limit")
    return pairs

def reconstruct(transfer, data, dest, length):
    lines = transfer.splitlines()
    version = int(lines[0])
    if version not in (1,2,3,4):
        raise ValueError("Unsupported transfer version")
    declared = int(lines[1])
    commands = []
    for line in lines[2 if version == 1 else 4:]:
        cmd, arg = line.split()
        if cmd not in ("new", "zero", "erase"):
            raise ValueError("Not a full independent OTA: " + cmd)
        commands.append((cmd, ranges(arg)))
    new_blocks = sum(b-a for cmd, pairs in commands if cmd == "new" for a,b in pairs)
    if new_blocks * BLOCK != length or not 0 < declared <= MAX_BLOCKS:
        raise ValueError("Data length or header mismatch")
    end = max(b for _,pairs in commands for _,b in pairs)
    # Reject overlapping new writes, which could conceal corrupt transfer data.
    intervals = sorted((a,b) for cmd, pairs in commands if cmd == "new" for a,b in pairs)
    if any(b > a2 for (_,b),(a2,_) in zip(intervals, intervals[1:])):
        raise ValueError("Overlapping new data")
    with dest.open("xb") as out:
        out.truncate(end*BLOCK)
        for cmd,pairs in commands:
            for a,b in pairs:
                if cmd != "new":
                    continue
                out.seek(a*BLOCK)
                remaining=(b-a)*BLOCK
                while remaining:
                    chunk=data.read(min(remaining, 1024*1024))
                    if not chunk:
                        raise ValueError("Truncated data")
                    out.write(chunk)
                    remaining-=len(chunk)
        if data.read(1):
            raise ValueError("Extra data")
    return {"transfer_version":version, "new_blocks":new_blocks, "image_bytes":end*BLOCK}

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def analyze(ota, out):
    if digest(ota) != EXPECTED:
        raise ValueError("OTA SHA256 does not match the inspected stock M6 1.0.4 file")
    out.mkdir(parents=True, exist_ok=False)
    report={"stock_ota_sha256":EXPECTED}
    with zipfile.ZipFile(ota) as z:
        if z.getinfo("system.patch.dat").file_size:
            raise ValueError("Incremental patch data not supported")
        transfer=z.read("system.transfer.list").decode("ascii")
        with z.open("system.new.dat") as data:
            report["system"]=reconstruct(transfer,data,out/"system.img",z.getinfo("system.new.dat").file_size)
        report["components"]={}
        for name in ("kernel","dtb","ramdisk","recovery"):
            with z.open(name) as source, (out/name).open("xb") as dst:
                shutil.copyfileobj(source,dst)
            report["components"][name]={"bytes":(out/name).stat().st_size,"sha256":digest(out/name)}
    with (out/"system.img").open("rb") as f:
        f.seek(1080)
        if f.read(2)!=b"\x53\xef":
            raise ValueError("Reconstructed system is not ext4")
    with (out/"kernel").open("rb") as f:
        kernel=f.read()
    versions=re.findall(rb"Linux version [ -~]{1,250}",kernel)
    report["kernel_versions"]=[v.decode("ascii") for v in versions[:5]]
    def debugfs(cmd):
        result=subprocess.run(["debugfs","-R",cmd,str(out/"system.img")],capture_output=True,text=True,check=True)
        return result.stdout.strip()
    report["android_properties"]=debugfs("cat /build.prop")
    if not report["android_properties"]:
        raise ValueError("Cannot read Android build.prop")
    report["hardware_libraries"]={p:debugfs("ls -p "+p) for p in ("/lib/hw","/lib64/hw","/vendor/lib/hw","/vendor/lib64/hw","/etc","/vendor/etc")}
    report["device_tree_header"]= (out/"dtb").read_bytes()[:16].hex()
    # dtc output is inspected, not repackaged or uploaded.
    if shutil.which("dtc"):
        dtc=subprocess.run(["dtc","-I","dtb","-O","dts",str(out/"dtb")],capture_output=True,text=True)
        report["dtc_success"]=dtc.returncode==0
        if dtc.returncode==0:
            report["dt_compatible"]=re.findall(r'compatible\s*=\s*([^;]+);',dtc.stdout)
            report["dt_model"]=re.findall(r'model\s*=\s*([^;]+);',dtc.stdout)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ota",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    print(json.dumps(analyze(a.ota,a.output),indent=2))
