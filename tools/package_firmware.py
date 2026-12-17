#!/usr/bin/env python3
"""Build a signed full-system recovery OTA candidate for a stock FW1.0.4 M6."""
import argparse
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from reconstruct_stock import EXPECTED, BLOCK, reconstruct, digest
from inspect_recovery import inspect, signature, ramdisk, run

FINGERPRINT="A4:0D:A8:0A:59:D1:70:CA:A9:50:CF:15:C1:8C:45:4D:47:A3:9B:26:98:9D:8B:64:0E:CD:74:5B:A7:1B:F5:DC"
SYSTEM_BYTES=1048576000
BASE="https://raw.githubusercontent.com/aosp-mirror/platform_build/android-7.0.0_r1/target/product/security/"
SCRIPT='''getprop("ro.product.device") == "smdk7270" || abort("DOT: wrong device");
getprop("ro.product.name") == "m6" || abort("DOT: only FiiO M6 is supported");
ui_print("DOT OS M6 RAM-250 candidate");
show_progress(1.0, 0);
block_image_update("/dev/block/platform/13540000.dwmmc0/by-name/system", package_extract_file("system.transfer.list"), "system.new.dat", "system.patch.dat") || abort("DOT: system update failed");
set_progress(1.0);
'''
UPDATE="META-INF/com/google/android/"

def transfer(size):
    if size != SYSTEM_BYTES or size%BLOCK: raise ValueError("Unexpected system geometry")
    n=size//BLOCK
    return "4\n"+str(n)+"\n0\n0\n"+"".join("new 2,%d,%d\n"%(a,min(a+8192,n)) for a in range(0,n,8192))

def package(ota,build,out,*,allow_insecure_test_key=False):
    if not allow_insecure_test_key:
        raise PermissionError("Stock-compatible OTA uses a public test key; explicit experimental opt-in required")
    if digest(ota)!=EXPECTED: raise ValueError("Wrong firmware")
    report=json.loads((build/"build-report.json").read_text())
    image=build/"DOT-M6-system.UNTESTED.img"
    if digest(image)!=report["candidate_system_sha256"] or image.stat().st_size!=SYSTEM_BYTES:
        raise ValueError("Image does not match validated build")
    run("e2fsck","-fn",str(image))
    recovery=inspect(ota)
    if not recovery["ramdisks"]["recovery"]["stock_signer_matches_embedded_rsa_modulus"]:
        raise ValueError("Stock signer not matched in recovery")
    if FINGERPRINT not in recovery["signature"]["signer_fingerprint"]:
        raise ValueError("Unexpected stock signer")
    if out.exists(): raise ValueError("Refusing to overwrite output")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="dot-ota-") as dirname:
        tmp=Path(dirname)
        cert=tmp/"testkey.x509.pem"; key=tmp/"testkey.pk8"
        for p in (cert,key):
            subprocess.run(["curl","--fail","--location","--proto","=https","--proto-redir","=https","--max-time","60","--output",str(p),BASE+p.name],check=True)
        if FINGERPRINT not in run("openssl","x509","-in",str(cert),"-noout","-fingerprint","-sha256"):
            raise ValueError("Public AOSP cert is not accepted stock cert")
        unsigned=tmp/"unsigned.zip"
        with zipfile.ZipFile(ota) as stock, zipfile.ZipFile(unsigned,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=False) as z:
            binary=stock.read(UPDATE+"update-binary")
            z.writestr(UPDATE+"update-binary",binary)
            z.writestr(UPDATE+"updater-script",SCRIPT)
            z.writestr("META-INF/com/android/metadata","ota-type=BLOCK\npre-device=smdk7270\npre-product=m6\npost-build=Android/m6/smdk7270:7.0/NRD90M/FiiO05191650:user/test-keys\n")
            z.writestr("system.transfer.list",transfer(image.stat().st_size))
            z.writestr("system.patch.dat",b"")
            z.write(image,"system.new.dat")
            members=ramdisk(stock.read("recovery"))
            props={k:v.decode("utf-8","replace") for k,v in members.items() if k.endswith("default.prop") and len(v)<65536}
        candidate=out/"DOT-OS-M6-v0.4-TESTKEY-UNTESTED.zip"
        subprocess.run(["signapk","-w",str(cert),str(key),str(unsigned),str(candidate)],check=True)
        verify=tmp/"verify";verify.mkdir()
        signed=signature(candidate,verify)
        if signed["signer_fingerprint"]!=recovery["signature"]["signer_fingerprint"]:
            raise ValueError("Signed package signer mismatch")
        with zipfile.ZipFile(candidate) as z:
            if z.read(UPDATE+"updater-script").decode()!=SCRIPT or z.read(UPDATE+"update-binary")!=binary:
                raise ValueError("Unexpected updater")
            allowed={UPDATE+"update-binary",UPDATE+"updater-script","META-INF/com/android/metadata","system.transfer.list","system.patch.dat","system.new.dat"}
            permitted_signature={"META-INF/MANIFEST.MF","META-INF/CERT.SF","META-INF/CERT.RSA","META-INF/com/android/otacert"}
            if not allowed.issubset(z.namelist()) or set(z.namelist())-allowed-permitted_signature:
                raise ValueError("Unexpected OTA entries")
            roundtrip=tmp/"roundtrip.img"
            with z.open("system.new.dat") as data:
                reconstruct(z.read("system.transfer.list").decode(),data,roundtrip,z.getinfo("system.new.dat").file_size)
            if digest(roundtrip)!=digest(image): raise ValueError("Block OTA roundtrip differs from validated image")
        signed.pop("modulus",None)
        result={"status":"signed full-system OTA candidate, physical recovery/boot not tested",
                "firmware_zip":candidate.name,"sha256":digest(candidate),"bytes":candidate.stat().st_size,
                "system_image_sha256":digest(image),"stock_ota_sha256":EXPECTED,
                "signature":signed,"original_recovery_key_match":True,"block_payload_roundtrip_verified":True,
                "writes":["system"],"preserves":["bootloader","kernel","dtb","ramdisk","recovery","ldfw","userdata"],
                "recovery_product_guard":"m6 and smdk7270 required", "recovery_default_properties":props,
                "test_key_warning":"Public AOSP test key; not secure production signing", "runtime_test":"not performed"}
        (out/"firmware-report.json").write_text(json.dumps(result,indent=2)+"\n")
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ota",type=Path);p.add_argument("build",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--allow-insecure-test-key", action="store_true", help="Explicit experimental opt-in; never production signing")
    a=p.parse_args()
    if not a.allow_insecure_test_key: p.error("Public stock-compatible test key requires --allow-insecure-test-key")
    print(json.dumps(package(a.ota,a.build,a.output,allow_insecure_test_key=a.allow_insecure_test_key),indent=2))
