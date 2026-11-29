#!/usr/bin/env python3
"""Retain the exact SE598 surface and repair the native preview readiness race."""
import hashlib,json,os,re
from pathlib import Path
R=Path('.deploy/engine-runtime/payload');U=Path('.deploy/engine-uv/payload')
def sha(b):return hashlib.sha256(b).hexdigest()
p=R/'manifest.json';m=json.loads(p.read_text())
scene='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
skin='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
assert m['assets']['swrlz-engine-v11.552.js']['sha256'] in ('7606b7730a430d65e7614861587bfa2817f2a7b94d1625a940aeabcf0d30fca4','4b3db7042bca35f7bd11d071cb00969ae83f67a4b2a1f5a08d2b1a4b55f62c54')
if m['qaOnly']:
 assert m['assets']['swrlz-engine-v11.552.js']['sha256']=='4b3db7042bca35f7bd11d071cb00969ae83f67a4b2a1f5a08d2b1a4b55f62c54'
u=json.loads((U/'manifest.json').read_text())
assert u['assets'][scene]['sha256']=='a9e0ed645fcb3192cc45f3058a004ba2a42f69f975ac1aed7134a4a7dec5b00f'
assert u['assets'][skin]['sha256']=='6401026646b598bf89e7b125673279fda072672ecbb74d1fa51c4acb5271e61f'
for rel,rec in u['assets'].items():
 b=(U/'overlay'/rel).read_bytes();assert sha(b)==rec['sha256'] and len(b)==rec['bytes']
clean=Path('surface-source/clean-runtime.js').read_bytes()
assert sha(clean)=='e66aa20884571b251a1d3dce116211fb79513835c950cc97d30d26af35c8a271'
fixture=Path('prior-fixture.js').read_bytes()
assert sha(fixture)=='4b3db7042bca35f7bd11d071cb00969ae83f67a4b2a1f5a08d2b1a4b55f62c54'
anchor='  if(!se594Selected().mesh?.material?.userData?.se594PBRDisplay)throw Error("Native display did not apply PBR");'
replacement='''  // renderParts recreates the material and starts a fresh asynchronous base-color decode.
  // Do not report PBR ready while the new texture is still empty.
  let ready=false;
  for(let i=0;i<140;i++){
   if(epoch!==state.epoch||r!==renderer2||!state.enabled)throw Error("PBR preview changed during loading");
   const live=se594Selected(),mat=live.mesh?.material,img=mat?.map?.image;
   if(mat?.userData?.se594PBRDisplay&&img?.width>0&&img?.height>0&&img.complete!==false&&se594Matches(live.part,live.mesh,paint)){
    r.initTexture?.(mat.map);
    atelierHDDirty=true;r.render(world,camera2);
    await new Promise(resolve=>requestAnimationFrame(resolve));
    const next=se594Selected().mesh?.material;
    if(next===mat&&epoch===state.epoch&&!r.getContext().isContextLost()){
     atelierHDDirty=true;r.render(world,camera2);ready=true;break;
    }
   }
   await new Promise(resolve=>setTimeout(resolve,60));
  }
  if(!ready)throw Error("PBR base color did not finish loading");
'''
def patch(data):
 s=data.decode();assert s.count(anchor)==1;return s.replace(anchor,replacement,1).encode()
new=patch(clean);qa=patch(fixture)
assert b'SWRLZ_GEOMETRY_QA_ONLY' not in new and b'SWRLZ_SE594_PBR_QA_ONLY' not in new
# Keep the original pixel gates and native toggle test intact. The production code must fix them.
out=Path('geometry-evidence');out.mkdir(exist_ok=True)
(out/'clean-runtime.js').write_bytes(new)
for name in ('geometry.json','uv-audit.json','SYNTHIA-SE598-PBR.glb'):
 (out/name).write_bytes((Path('surface-source')/name).read_bytes())
(R/'overlay/swrlz-engine-v11.552.js').write_bytes(qa)
m['cleanGeometryRuntime']=dict(sha256=sha(new),bytes=len(new))
m['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(qa),bytes=len(qa))
m['requiredStarterAssets']=u['assets'];m['qaOnly']=True
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native texture-ready review']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID'])
p.write_text(json.dumps(m,indent=2)+'\n')
u.update(candidate='se599-synthia-surface-ready',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']))
(U/'manifest.json').write_text(json.dumps(u,indent=2)+'\n')
(out/'readiness-build.json').write_text(json.dumps(dict(clean=m['cleanGeometryRuntime'],candidate=m['assets']['swrlz-engine-v11.552.js'],scene=u['assets'][scene],skin=u['assets'][skin]),indent=2))
print('SE599_READY_BUILD',m['cleanGeometryRuntime'],m['assets']['swrlz-engine-v11.552.js'])
