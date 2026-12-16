#!/usr/bin/env python3
"""Inspect signed stock OTA and embedded recovery/ramdisk, without running vendor code."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path
from reconstruct_stock import EXPECTED, digest

def run(*args):
    return subprocess.run(args,capture_output=True,text=True,check=True).stdout.strip()

def cpio(data):
    pos=0
    while pos+110<=len(data):
        if data[pos:pos+6] not in (b"070701",b"070702"):
            raise ValueError("Not a newc CPIO archive")
        h=[int(data[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
        size,namesize=h[6],h[11]
        pos+=110
        if namesize<1 or pos+namesize>len(data): raise ValueError("Invalid CPIO name")
        name=data[pos:pos+namesize-1].decode("utf-8","replace").lstrip("./")
        pos=(pos+namesize+3)&~3
        if pos+size>len(data): raise ValueError("Truncated CPIO entry")
        if name=="TRAILER!!!": return
        yield name,data[pos:pos+size]
        pos=(pos+size+3)&~3

def ramdisk(data):
    candidates=[0]
    candidates.extend(m.start() for m in re.finditer(rb"\x1f\x8b\x08",data[:4096]) if m.start()!=0)
    for pos in candidates:
        try:
            if data[pos:pos+3]==b"\x1f\x8b\x08":
                d=zlib.decompressobj(31)
                raw=d.decompress(data[pos:],64*1024*1024)
                if not d.eof: continue
            else:
                raw=data[pos:]
            start=raw.find(b"070701",0,4096)
            if start<0: continue
            members=dict(cpio(raw[start:]))
            if members: return members
        except (ValueError,zlib.error):
            pass
    return {}

def signature(ota,tmp):
    length=ota.stat().st_size
    with ota.open("rb") as f:
        f.seek(-6,2)
        start,marker,size=struct.unpack("<H2sH",f.read(6))
        if marker!=b"\xff\xff" or not 6<start<=size or length<size+22:
            raise ValueError("No valid recovery signature footer")
        f.seek(length-size-22)
        end=f.read(size+22)
        if end[:4]!=b"PK\x05\x06" or end[4:].find(b"PK\x05\x06")>=0:
            raise ValueError("Invalid ZIP EOCD")
        f.seek(length-start)
        sig=tmp/"signature.der"; sig.write_bytes(f.read(start-6))
        f.seek(0)
        remaining=length-size-2
        content=tmp/"signed-content"
        with content.open("wb") as out:
            while remaining:
                chunk=f.read(min(remaining,1024*1024))
                if not chunk: raise ValueError("Truncated signed data")
                out.write(chunk); remaining-=len(chunk)
    signer=tmp/"signer.pem"
    run("openssl","cms","-verify","-binary","-inform","DER","-in",str(sig),"-content",str(content),"-noverify","-signer",str(signer),"-out","/dev/null")
    modulus=run("openssl","x509","-in",str(signer),"-noout","-modulus").split("=",1)[-1]
    return {"whole_file_signature_verified":True,
            "signer_fingerprint":run("openssl","x509","-in",str(signer),"-noout","-fingerprint","-sha256"),
            "subject":run("openssl","x509","-in",str(signer),"-noout","-subject"),
            "modulus":modulus}

def recovery_moduli(keys):
    # dumpkey's RSA modulus is a little-endian array of 32-bit words.
    found=[]
    for match in re.finditer(rb"\{\s*(\d+)\s*,\s*(?:0x[0-9a-fA-F]+|\d+)\s*,\s*\{([^}]+)\}",keys):
        count=int(match.group(1))
        nums=[int(w.strip(),0) for w in match.group(2).split(b",") if w.strip()]
        if count==len(nums) and all(0<=n<=0xffffffff for n in nums):
            found.append(format(sum(n<<(32*i) for i,n in enumerate(nums)),"X"))
    return found

def inspect(ota):
    if digest(ota)!=EXPECTED: raise ValueError("Not the verified FiiO 1.0.4 OTA")
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        sig=signature(ota,tmp)
        mod=sig.pop("modulus")
        report={"stock_ota_sha256":EXPECTED,"signature":sig,"ramdisks":{}}
        with zipfile.ZipFile(ota) as z:
            for name in ("ramdisk","recovery"):
                data=z.read(name); members=ramdisk(data)
                fstabs={k:v.decode("utf-8","replace") for k,v in members.items() if "fstab" in k.rsplit("/",1)[-1] and len(v)<65536}
                keys=members.get("res/keys",b"")
                report["ramdisks"][name]={"head":data[:16].hex(),"cpio_members":len(members),
                    "fstab":fstabs,"recovery_keys_found":bool(keys),
                    "stock_signer_matches_embedded_rsa_modulus":mod in recovery_moduli(keys),
                    "init_files":sorted(k for k in members if k.endswith(".rc"))}
            cert=tmp/"ota.x509.pem"; cert.write_bytes(z.read("META-INF/com/android/otacert"))
            report["ota_certificate_fingerprint"]=run("openssl","x509","-in",str(cert),"-noout","-fingerprint","-sha256")
        report["note"]="Original signature verification is not authorization for a modified OTA; no signing key or device boot verified."
        return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("ota",type=Path);print(json.dumps(inspect(p.parse_args().ota),indent=2))
