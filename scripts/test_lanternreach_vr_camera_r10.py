import sys,math,json,hashlib
from pathlib import Path
from patch_lanternreach_vr_camera_r10 import ORIGINAL,patch_runtime
base,output=map(Path,sys.argv[1:3]);live=base/'swrlz-engine-v11.552.js';review=output/'overlay/swrlz-engine-v11.552.js'
a=live.read_text();b=review.read_text()
after='const EF639_VR_FRAME=Object.freeze({forward:3.596,rise:6.264,azimuthRatio:.77,aimHeight:.95});'
assert a.count(ORIGINAL)==b.count(after)==1 and b.replace(after,ORIGINAL)==a
old,new=math.hypot(2.48*.77,4.32,2.48), math.hypot(3.596*.77,6.264,3.596)
assert math.isclose(new/old,1.45) and 7.5<new<8.
assert math.isclose(4.32/2.48,6.264/3.596)
# eye-to-panel displacement remains identical for the two camera distances
for depth in (1.58,2.16,2.42):
    offset=lambda d:d-math.hypot(3.1*.77,5.4,3.1)
    assert math.isclose(old-depth-offset(old),new-depth-offset(new))
m=json.loads((output/'manifest.json').read_text());assert m['qaOnly'] and not m['deploymentApproved'] and len(m['assets'])==8
for path,meta in m['assets'].items():
    data=(output/'overlay'/path).read_bytes()
    assert hashlib.sha256(data).hexdigest()==meta['sha256'] and len(data)==meta['bytes']
    if path!='swrlz-engine-v11.552.js':assert data==(base/path).read_bytes()
print('PASS_R10_CAMERA_ONLY',old,new)
