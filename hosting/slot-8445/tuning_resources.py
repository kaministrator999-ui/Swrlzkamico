"""Host-wide observations, not per-process peak memory."""
import os
from pathlib import Path

def resources():
    mem={}
    for line in Path("/proc/meminfo").read_text().splitlines():
        parts=line.split()
        if parts[0] in ("MemTotal:","MemAvailable:","SwapTotal:","SwapFree:"):
            mem[parts[0]]=int(parts[1])*1024
    vm=dict(line.split() for line in Path("/proc/vmstat").read_text().splitlines())
    page=os.sysconf("SC_PAGE_SIZE")
    return {"ram_used_bytes":mem["MemTotal:"]-mem["MemAvailable:"],
            "swap_used_bytes":mem["SwapTotal:"]-mem["SwapFree:"],
            "swap_in_bytes":int(vm["pswpin"])*page,
            "swap_out_bytes":int(vm["pswpout"])*page}
