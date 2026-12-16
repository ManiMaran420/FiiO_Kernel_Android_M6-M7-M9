#!/usr/bin/env python3
"""Build a non-flashable DOT system candidate from the exact stock OTA and a compiled APK."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path
from reconstruct_stock import analyze, digest
from ram_profile import tune, CHANGES, TARGET_MIB

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = "/app/DOTLauncher"
APP_PATH = APP_DIR + "/DOTLauncher.apk"

def run(*args):
    p = subprocess.run(args, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(f"{args[0]} returned {p.returncode}: {p.stdout}\n{p.stderr}")
    return p.stdout

def debug(image, cmd, write=False):
    return run("debugfs", *(["-w"] if write else []), "-R", cmd, str(image))

def entries(output):
    for line in output.splitlines():
        # debugfs ls -p: /inode/mode/uid/gid/name/size/
        parts = line.split("/")
        if len(parts) >= 7 and parts[1].isdigit():
            name = parts[5]
            if name not in (".", "..") and re.fullmatch(r"[a-zA-Z0-9._+@-]+", name):
                yield name, int(parts[2], 8)

def find_reference(image):
    for name, mode in entries(debug(image, "ls -p /app")):
        if not stat.S_ISDIR(mode) or name == "DOTLauncher":
            continue
        directory = "/app/" + name
        for apk, mode in entries(debug(image, "ls -p " + directory)):
            if stat.S_ISREG(mode) and apk.endswith(".apk"):
                return directory, directory + "/" + apk
    raise ValueError("No stock system APK available to establish metadata")

def verify_mode(image, path, mode):
    info = debug(image, "stat " + path)
    if not re.search(r"Mode:\s+0?" + format(mode, "o") + r"\b", info):
        raise ValueError("Wrong inode mode for " + path + ": " + info)
    if not re.search(r"User:\s+0\s+Group:\s+0\b", info):
        raise ValueError("Wrong inode ownership: " + path)

def get_label(image, path, target):
    debug(image, "ea_get -f " + str(target) + " " + path + " security.selinux")
    if not target.is_file():
        raise ValueError("Missing security.selinux on " + path)
    label = target.read_bytes()
    if label.rstrip(b"\0") != b"u:object_r:system_file:s0":
        raise ValueError("Unexpected stock SELinux label: " + repr(label))
    return label

def file_hash(image, path, output):
    if output.exists():
        output.unlink()
    debug(image, "dump " + path + " " + str(output))
    if not output.is_file():
        raise ValueError("Failed to read " + path)
    result = digest(output)
    output.unlink()
    return result

def check_apk(apk):
    if apk.stat().st_size > 5 * 1024 * 1024:
        raise ValueError("DOT Launcher exceeds 5 MiB budget")
    with zipfile.ZipFile(apk) as z:
        if not {"AndroidManifest.xml", "classes.dex"}.issubset(z.namelist()):
            raise ValueError("Compiled APK missing required entries")
        if any(n.startswith("lib/") for n in z.namelist()):
            raise ValueError("Expected ABI-independent Java-only launcher")
        if z.testzip() is not None:
            raise ValueError("Corrupt APK")

def build(ota, apk, out):
    check_apk(apk)
    lock = json.loads((ROOT / "device/fiio/m6/stock.lock.json").read_text())
    out.mkdir(parents=True, exist_ok=False)
    report = analyze(ota, out / "stock")
    src = out / "stock/system.img"
    candidate = out / "DOT-M6-system.UNTESTED.img"
    if src.stat().st_size != lock["system_image_bytes"]:
        raise ValueError("Unexpected stock partition geometry")
    # Android's legacy image builder leaves inode bitmap padding unset.
    # Accept only this known legacy-format difference; never repair the stock original.
    stock_check = subprocess.run(["e2fsck","-fn",str(src)],capture_output=True,text=True)
    stock_padding = False
    if stock_check.returncode:
        lines = [line.strip() for line in stock_check.stdout.splitlines() if line.strip()]
        expected = "Padding at end of inode bitmap is not set. Fix? no"
        if stock_check.returncode != 4 or expected not in lines or any(
            "Fix?" in line and line != expected for line in lines
        ) or any(not (line.startswith("Pass ") or line == expected or
                      line == "system: ********** WARNING: Filesystem still has errors **********" or
                      re.fullmatch(r"system: \d+/\d+ files \([^)]*\), \d+/\d+ blocks",line))
                 for line in lines):
            raise ValueError("Unexpected stock filesystem issues: " + stock_check.stdout + stock_check.stderr)
        stock_padding = True
    shutil.copyfile(src, candidate)
    if stock_padding:
        repair = subprocess.run(["e2fsck","-fy",str(candidate)],capture_output=True,text=True)
        if repair.returncode not in (0,1):
            raise ValueError("Candidate bitmap padding repair failed: " + repair.stdout + repair.stderr)
        run("e2fsck","-fn",str(candidate))
    reference_dir, reference_apk = find_reference(src)
    if APP_DIR.rsplit("/", 1)[1] in dict(entries(debug(src, "ls -p /app"))):
        raise ValueError("DOT is already present in input")
    with tempfile.TemporaryDirectory(prefix="dot-image-") as directory:
        tmp = Path(directory)
        dir_label = get_label(src, reference_dir, tmp / "dir.label")
        apk_label = get_label(src, reference_apk, tmp / "apk.label")
        shutil.copyfile(apk, tmp / "launcher.apk")
        debug(candidate, "mkdir " + APP_DIR, True)
        debug(candidate, "write " + str(tmp / "launcher.apk") + " " + APP_PATH, True)
        for name, mode, label in ((APP_DIR, "040755", "dir.label"), (APP_PATH, "0100644", "apk.label")):
            for field, value in (("uid", "0"), ("gid", "0"), ("mode", mode)):
                debug(candidate, "set_inode_field " + name + " " + field + " " + value, True)
            debug(candidate, "ea_set -f " + str(tmp / label) + " " + name + " security.selinux", True)
        verify_mode(candidate, APP_DIR, 0o755)
        verify_mode(candidate, APP_PATH, 0o644)
        if get_label(candidate, APP_DIR, tmp / "new-dir.label") != dir_label:
            raise ValueError("Directory label mismatch")
        if get_label(candidate, APP_PATH, tmp / "new-apk.label") != apk_label:
            raise ValueError("APK label mismatch")
        if file_hash(candidate, APP_PATH, tmp / "dump") != digest(apk):
            raise ValueError("Embedded APK mismatch")
        # Rebuild build.prop with only the exact, verified ART heap-start change.
        propfile = tmp / "stock.prop"
        debug(src, "dump /build.prop " + str(propfile))
        old_prop_hash = digest(propfile)
        patched = tmp / "dot.prop"
        patched.write_bytes(tune(propfile.read_bytes().decode("utf-8")).encode("utf-8"))
        prop_label = get_label(src, "/build.prop", tmp / "prop.label")
        verify_mode(src, "/build.prop", 0o644)
        debug(candidate, "rm /build.prop", True)
        debug(candidate, "write " + str(patched) + " /build.prop", True)
        for field,value in (("uid","0"),("gid","0"),("mode","0100644")):
            debug(candidate, "set_inode_field /build.prop " + field + " " + value, True)
        debug(candidate, "ea_set -f " + str(tmp/"prop.label") + " /build.prop security.selinux", True)
        verify_mode(candidate,"/build.prop",0o644)
        if get_label(candidate,"/build.prop",tmp/"new-prop.label") != prop_label or file_hash(candidate,"/build.prop",tmp/"dump") != digest(patched):
            raise ValueError("RAM profile failed read-back")
        new_prop_hash = digest(patched)
        app_inventory = {}
        for folder in ("/app","/priv-app"):
            app_inventory[folder] = [name for name,mode in entries(debug(src,"ls -p "+folder))]
        preserved = {}
        for path in ["/framework/framework.jar", "/framework/services.jar"] + [p.removeprefix("/system") for p in lock["hardware_hal_paths"]]:
            old = file_hash(src, path, tmp / "dump")
            new = file_hash(candidate, path, tmp / "dump")
            if old != new:
                raise ValueError("Protected stock file changed: " + path)
            preserved[path] = old
    if candidate.stat().st_size != src.stat().st_size:
        raise ValueError("System geometry changed")
    run("e2fsck", "-fn", str(candidate))
    result = {"status":"offline-verified, NOT flashable", "android":lock["android_release"],
              "stock_ota_sha256":digest(ota), "system_image_bytes":candidate.stat().st_size,
              "stock_system_sha256":digest(src), "candidate_system_sha256":digest(candidate),
              "launcher_sha256":digest(apk), "installed_path":"/system"+APP_PATH,
              "ram_target_mib":TARGET_MIB, "ram_target_verified":False, "ram_property_changes":CHANGES,
              "stock_build_prop_sha256":old_prop_hash, "candidate_build_prop_sha256":new_prop_hash,
              "stock_application_inventory":app_inventory, "preserved_files":preserved, "stock_component_hashes":report["components"],
              "filesystem_check":"e2fsck -fn passed", "legacy_inode_bitmap_padding_fixed_on_candidate":stock_padding, "runtime_test":"not performed",
              "signing":"no accepted recovery signing key or verified boot authorization established"}
    (out / "build-report.json").write_text(json.dumps(result, indent=2)+"\n")
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ota",type=Path)
    p.add_argument("apk",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    print(json.dumps(build(a.ota,a.apk,a.out),indent=2))
