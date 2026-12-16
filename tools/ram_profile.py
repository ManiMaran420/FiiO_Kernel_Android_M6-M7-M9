"""Conservative Nougat RAM profile. Only change verified properties."""
import re

TARGET_MIB = 250
EXPECTED = {
    "ro.config.low_ram": "true",
    "dalvik.vm.heapstartsize": "32m",
    "dalvik.vm.heapgrowthlimit": "96m",
    "dalvik.vm.heapsize": "256m",
    "dalvik.vm.dex2oat-threads": "1",
}
CHANGES = {"dalvik.vm.heapstartsize": "8m"}

def properties(text):
    result = {}
    for line in text.splitlines():
        if line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() in EXPECTED:
            if key.strip() in result:
                raise ValueError("Duplicate tracked property: " + key)
            result[key.strip()] = value.strip()
    return result

def tune(text):
    if properties(text) != EXPECTED:
        raise ValueError("Stock RAM parameters differ; refusing to guess")
    for key, value in CHANGES.items():
        text, count = re.subn(r"(?m)^"+re.escape(key)+r"=[^\r\n]*", key+"="+value, text)
        if count != 1:
            raise ValueError("Cannot patch exactly one property: "+key)
    return text

def sample(meminfo):
    fields = {}
    for line in meminfo.splitlines():
        m = re.fullmatch(r"(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+) kB", line.strip())
        if m:
            fields[m.group(1)] = int(m.group(2))
    if not {"MemTotal","MemAvailable"}.issubset(fields):
        raise ValueError("Kernel lacks MemAvailable; cannot compare against defined target")
    if not 0 <= fields["MemAvailable"] <= fields["MemTotal"]:
        raise ValueError("Invalid memory counters")
    return {"used_mib":round((fields["MemTotal"]-fields["MemAvailable"])/1024,2),
            "available_mib":round(fields["MemAvailable"]/1024,2),
            "usable_mib":round(fields["MemTotal"]/1024,2),
            "swap_total_mib":round(fields.get("SwapTotal",0)/1024,2),
            "swap_used_mib":round((fields.get("SwapTotal",0)-fields.get("SwapFree",0))/1024,2)}
