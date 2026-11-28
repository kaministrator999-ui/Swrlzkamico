#!/usr/bin/env python3
"""Stage user-authored humanoid texture and its exact anatomical UV atlas.
Uses existing authorized asset overlay. No engine geometry, user projects or runtime promotion.
"""
import base64,hashlib,io,json,os,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw
root=Path('.deploy/engine-uv/payload')
rt=Path('.deploy/engine-runtime/payload')
scene='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
paint='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
guide='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
asset_paths=[scene,paint,guide]
def digest(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
m=json.loads((root/'manifest.json').read_text());runtime=json.loads((rt/'manifest.json').read_text())
assert not runtime['qaOnly'] and runtime['browserReceipt']['realStarterCard']
old={rel:(root/'overlay'/rel).read_bytes() for rel in asset_paths}
for rel,b in old.items():
    assert digest(b)==m['assets'][rel]['sha256']==runtime['requiredStarterAssets'][rel]['sha256']
assert digest(old[scene])=='05b40cd4aa751760b371265cf73047485065175a9b6e742e33d47871ec1da2fb'
raw=Path('assets-source/humanoid-anatomical-user-texture.webp').read_bytes()
assert digest(raw)=='fbbc10d49ae9480d2c354627f19aa8f57934c4a1eef805d9afb5300258560ddb'
im=Image.open(io.BytesIO(raw));im.load()
assert im.size==(1536,1536) and im.mode=='RGB'
buf=io.BytesIO()
kw={'icc_profile':im.info['icc_profile']} if im.info.get('icc_profile') else {}
im.save(buf,format='PNG',optimize=True,**kw)
png=buf.getvalue()
assert Image.open(io.BytesIO(png)).tobytes()==im.tobytes(),'Pixel conversion must be lossless'
assert len(png)<8*1024*1024
data=json.loads(old[scene]);part=data['project']['modelAtelier']['parts'][0];mesh=part['topologyMesh']
# Use exact same algorithm and same original mesh as the exported guide.
r=json.loads(subprocess.check_output(['node','--input-type=module','-e',"""
import fs from 'node:fs';
import {anatomicalUV559} from './scripts/ovh_uv_anatomical_v11_559.mjs';
const s=JSON.parse(fs.readFileSync('.deploy/engine-uv/payload/overlay/scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json','utf8'));
const m=s.project.modelAtelier.parts[0].topologyMesh,r=anatomicalUV559(m);
if(!r.changed||r.report.packing.interChartBoundingBoxOverlap)throw Error('Anatomical layout failed');
console.log(JSON.stringify({uvs:r.uvs,report:r.report}));
"""]))
assert abs(r['report']['packing']['candidateTriangleArea']-.4180033842933)<1e-7
assert len(r['uvs'])==len(mesh['uvs'])
mesh['uvs']=r['uvs']
part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(png).decode(),uvPaintOffset=[0,0],uvPaintMaxSize=0,uvPaintSourceW=1536,uvPaintSourceH=1536,uvPaintSourceBytes=len(png),color='#ffffff')
# Build the paired guide from actual chart edges; never trace or resize the supplied artwork.
n=2048;out=Image.new('RGB',(n,n),'white');d=ImageDraw.Draw(out)
uv=mesh['uvs'];ix=mesh['indices'];edges={}
def point(i):return (round(uv[2*i],6),round(uv[2*i+1],6))
for k in range(0,len(ix),3):
    f=ix[k:k+3]
    for a,b in zip(f,f[1:]+f[:1]):
        key=tuple(sorted((point(a),point(b))))
        edges[key]=edges.get(key,0)+1
for (a,b),count in edges.items():
    if count==1:d.line([(a[0]*(n-1),(1-a[1])*(n-1)),(b[0]*(n-1),(1-b[1])*(n-1))],fill='#0f172a',width=4)
g=io.BytesIO();out.save(g,format='PNG',optimize=True)
new={scene:(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n').encode(),paint:png,guide:g.getvalue()}
before=json.loads(old[scene])['project']['modelAtelier']['parts'][0]['topologyMesh']
assert mesh['positions']==before['positions'] and mesh['indices']==before['indices']
assert all(digest(new[k])!=digest(old[k]) for k in asset_paths),'Three-file overlay must be atomic'
for rel,b in new.items():
    (root/'overlay'/rel).write_bytes(b)
    m['assets'][rel]={'baselineGitBlobSha1':gitblob(old[rel]),'sha256':digest(b),'bytes':len(b)}
m.update(candidate='user-anatomical-robot-texture',baselineCommit=os.environ['GITHUB_SHA'],candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),artifactId=None,textureSourceSha256=digest(raw),texturePngSha256=digest(png),anatomicalReport=r['report'])
(root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
runtime['requiredStarterAssets']=m['assets']
runtime['browserReceipt']={'realStarterCard':False,'errors':['Awaiting textured starter browser verification']}
runtime['textureSourceSha256']=digest(raw)
runtime['texturePngSha256']=digest(png)
# Test-only candidate module, restored byte-for-byte prior to promotion.
module=rt/'overlay/swrlz-engine-v11.552.js'
clean=module.read_bytes()
assert digest(clean)==runtime['assets']['swrlz-engine-v11.552.js']['sha256']
fixture=Path('scripts/ovh_humanoid_texture_fixture.js').read_text().replace('__TEXTURE_SHA256__',digest(png))
anchor='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
s=clean.decode();assert s.count(anchor)==1,'Unexpected runtime anchor'
s=s.replace(anchor,fixture+'\n'+anchor,1)
module.write_text(s)
runtime['cleanTextureRuntime']=runtime['assets']['swrlz-engine-v11.552.js']
runtime['assets']['swrlz-engine-v11.552.js']={'sha256':digest(module.read_bytes()),'bytes':module.stat().st_size}
runtime['qaOnly']=True
(rt/'manifest.json').write_text(json.dumps(runtime,indent=2)+'\n')
print('SWRLZ_TEXTURE_STAGED',json.dumps({'source':digest(raw),'png':digest(png),'scene':digest(new[scene]),'dimensions':[1536,1536],'vertices':len(mesh['positions'])//3,'triangles':len(mesh['indices'])//3,'coverage':r['report']['packing']['candidateTriangleArea']}))
