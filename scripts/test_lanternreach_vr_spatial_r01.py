#!/usr/bin/env python3
"""Source preservation check for VR-only patch layered on the held candidate."""
import pathlib,hashlib,sys,subprocess
from patch_lanternreach_vr_spatial_r01 import patch_runtime
base=pathlib.Path(sys.argv[1]);cand=pathlib.Path(sys.argv[2])
js="swrlz-engine-v11.552.js";old=(base/js).read_text();new=(cand/js).read_text()
assert patch_runtime(old)==new
for p in base.rglob('*'):
    if p.is_file() and p.name!=js:
        assert p.read_bytes()==(cand/p.relative_to(base)).read_bytes(),p
assert set(p.relative_to(base) for p in base.rglob('*') if p.is_file())==set(p.relative_to(cand) for p in cand.rglob('*') if p.is_file())
def section(s,a,b):
    x=s.index(a);return s[x:s.index(b,x)]
assert section(old,'function ef638InventoryActive()','function ef194RefreshHud(')==section(new,'function ef638InventoryActive()','function ef194RefreshHud('),'Flat inventory changed'
assert section(old,' // XR returned above; adjust only','function ef194StickInput()')==section(new,' // XR returned above; adjust only','function ef194StickInput()'),'Native desktop camera changed'
assert section(old,'const ef637SlotShapes','function ef638InventoryActive()')==section(new,'const ef637SlotShapes','function ef638InventoryActive()'),'Flat side panels changed'
assert 'if(!v?.open' not in new[new.index('function ef639SpatialHit'):new.index('function ef639SpatialSelect')]
assert 'if(ef639SpatialSelect(ef194.session,record))return;' in new
assert "renderer.xr.getSession()?.inputSources" in new
assert "if(v.open&&v.dirty)ef639DrawPanel(v,data)" in new
assert "ef639ReleaseSpatial(s);s.xrRestPose=null;" in new
assert "const stick=spatialModal?null:ef194StickInput();" in new
subprocess.run(['node','--check',str(cand/js)],check=True)
print("PASS source-only VR patch; exact flat inventory, side panels, camera, HTML/assets preserved; JS SHA256",hashlib.sha256((cand/js).read_bytes()).hexdigest())
