#!/usr/bin/env python3
"""Verify R02 modifies only the R01 spatial module."""
from pathlib import Path
import argparse,subprocess
from patch_lanternreach_vr_spatial_r02 import patch_runtime
p=argparse.ArgumentParser();p.add_argument("--r01",required=True,type=Path);p.add_argument("--r02",required=True,type=Path);a=p.parse_args()
name="swrlz-engine-v11.552.js";old=(a.r01/name).read_text();new=(a.r02/name).read_text()
assert patch_runtime(old)==new
start1="// Lanternreach VR spatial R01."
start2="// Lanternreach VR spatial R02."
end="function ef194MoveCamera(immediate=false){"
assert old[:old.index(start1)]==new[:new.index(start2)]
assert old[old.index(end):]==new[new.index(end):]
old_files={f.relative_to(a.r01) for f in a.r01.rglob("*") if f.is_file()}
new_files={f.relative_to(a.r02) for f in a.r02.rglob("*") if f.is_file()}
assert old_files==new_files
for f in old_files-{Path(name)}: assert (a.r01/f).read_bytes()==(a.r02/f).read_bytes(),f
for id in ("inventory","equipment","stats","skills"): assert "id:'"+id+"'" in new
subprocess.run(["node","--check",str(a.r02/name)],check=True)
print("PASS_R02_MODULE_ONLY")
