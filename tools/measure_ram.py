#!/usr/bin/env python3
"""Read-only real-device memory measurement; no forced cache clearing."""
import argparse
import json
import statistics
import subprocess
import time
from ram_profile import sample, TARGET_MIB

def adb(*args):
    return subprocess.check_output(["adb","shell",*args],text=True).replace("\r","").strip()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", choices=["stock-idle","dot-idle","playback","foreground"],required=True)
    p.add_argument("--settle",type=int,default=120)
    p.add_argument("--samples",type=int,default=5)
    p.add_argument("--interval",type=int,default=10)
    a=p.parse_args()
    if a.settle<0 or a.samples<3 or a.interval<1:
        p.error("settle >= 0, samples >= 3, interval >= 1")
    if adb("getprop","ro.product.device")!="smdk7270" or adb("getprop","ro.product.model")!="FiiO M6":
        raise SystemExit("Expected FiiO M6 smdk7270")
    if adb("getprop","sys.boot_completed")!="1":
        raise SystemExit("Wait for boot completion")
    time.sleep(a.settle)
    rows=[]
    for i in range(a.samples):
        rows.append(sample(adb("cat","/proc/meminfo")))
        if i+1<a.samples:
            time.sleep(a.interval)
    peak=max(r["used_mib"] for r in rows)
    result={"label":a.label,"target_mib":TARGET_MIB,"samples":rows,
            "median_used_mib":statistics.median(r["used_mib"] for r in rows),
            "peak_used_mib":peak,"idle_target_met":peak<=TARGET_MIB if a.label.endswith("-idle") else None,
            "heapstartsize":adb("getprop","dalvik.vm.heapstartsize"),
            "low_ram":adb("getprop","ro.config.low_ram"),
            "meminfo":adb("dumpsys","meminfo"),"swaps":adb("cat","/proc/swaps")}
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
