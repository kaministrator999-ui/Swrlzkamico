#!/usr/bin/env python3
"""SE575: moderate slimming and rounded cranial crown, on the exact SE574 mesh.
Retain every UV, index, material byte, accessory component and body vertex."""
import hashlib,json,math,os,subprocess
from pathlib import Path
from collections import Counter
import numpy as np
R=Path('.deploy/engine-uv/payload')
T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
BASE='5997b2563930e02a51bd6464d33732403de23c72'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def ga(t,c,w):return np.exp(-((t-c)/w)**2)
old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
assert sha(old[S])=='48eec9129f958fb2de1c8217877e70718cedeca57fcc7b4dddf6ce322017c54d'
assert sha(old[P])=='abedfcc61701ea9e4763889bf739258db8ea03caa6f5666345f00a278405489a'
assert sha(old[G])=='d50958f0f5450ab06bb194d1fd9bc84fdbfce99904cf13d1c98942e23b549549'
scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
p=np.array(m['positions'],dtype=np.float64).reshape(-1,3)
f=np.array(m['indices'],dtype=np.int64).reshape(-1,3)
assert p.shape==(8880,3) and f.shape==(15302,3)
body=6763
x,y,z=p.T
w=smooth((y-4.15)/.16);cheek=ga(y,4.39,.14);jaw=ga(y,4.30,.09)
cap=smooth((y-4.62)/.14);side=smooth(abs(x)/.18);front=smooth(z/.17);back=smooth(-z/.19)
q=p.copy()
# One continuous, orientation-preserving deformation for all head surfaces.
# This keeps temple discs, eye lenses, crown trim and facial UVs aligned.
q[:,0]=x*(1-w*(.055+.064*cheek+.026*jaw-.025*ga(y,4.715,.055)+.045*smooth((abs(x)-.24)/.07)))
q[:,2]=z*(1-w*(.04+.045*cheek*side+.025*back))
q[:,1]=y+w*(-.023*cap+.006*ga(y,4.695,.045)+.012*jaw*side*front)
q=np.round(q,6)
assert np.array_equal(p[y<=4.15],q[y<=4.15])
u=p[f];v=q[f]
a=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]);b=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
l=np.linalg.norm(a,axis=1);k=np.linalg.norm(b,axis=1)
ratio=k/l;cos=(a*b).sum(1)/(k*l)
assert np.isfinite(q).all() and ratio.min()>.72 and ratio.max()<1.12 and cos.min()>.94
def incidence(points):
 pts=list(map(tuple,points.tolist()))
 return Counter(tuple(sorted((pts[i],pts[j]))) for tri in f.tolist() for i,j in zip(tri,tri[1:]+tri[:1]))
assert set(incidence(p).values())=={2} and set(incidence(q).values())=={2}
assert len(incidence(p))==len(incidence(q))==22953
mask=p[:body,1]>4.2
def width(points):return float(2*np.abs(points[:body][mask,0]).max())
def section(points,lo,hi):
 ix=(p[:body,1]>=lo)&(p[:body,1]<=hi)
 return float(2*np.abs(points[:body][ix,0]).max())
report=dict(vertices=len(p),triangles=len(f),changedVertices=int(np.any(p!=q,axis=1).sum()),headWidthBefore=width(p),headWidthAfter=width(q),cheekWidthBefore=section(p,4.34,4.46),cheekWidthAfter=section(q,4.34,4.46),jawWidthBefore=section(p,4.26,4.34),jawWidthAfter=section(q,4.26,4.34),crownHeightBefore=float(y.max()),crownHeightAfter=float(q[:,1].max()),headDepthBefore=float(np.ptp(p[:body][mask,2])),headDepthAfter=float(np.ptp(q[:body][mask,2])),minAreaRatio=float(ratio.min()),minNormalCosine=float(cos.min()),uvsUnchanged=True,indicesUnchanged=True,skinUnchanged=True,closedPhysicalEdges=22953)
assert .90<width(q)/width(p)<.95
assert .85<report['cheekWidthAfter']/report['cheekWidthBefore']<.92
m['positions']=q.reshape(-1).tolist()
new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
# Compare all non-position data, not merely UV vertex counts.
before=json.loads(old[S]);after=json.loads(new)
after['project']['modelAtelier']['parts'][0]['topologyMesh']['positions']=before['project']['modelAtelier']['parts'][0]['topologyMesh']['positions']
assert after==before
(R/'overlay'/S).write_bytes(new)
manifest=json.loads((R/'manifest.json').read_text())
for rel,data in {S:new,P:old[P],G:old[G]}.items():
 # Expected live baseline is the last actual production release, not a QA scene.
 baseline=subprocess.check_output(['git','show',BASE+':'+str(R/'overlay'/rel)])
 manifest['assets'][rel]={'baselineGitBlobSha1':blob(baseline),'sha256':sha(data),'bytes':len(data)}
manifest.update(candidate='se575-synthia-slim-rounded-head',baselineCommit=BASE,candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']))
(R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js'
clean=runtime.read_bytes();assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
s=clean.decode();assert s.count(marker)==1
runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se575.js').read_text()+'\n'+marker,1))
rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js']
rt['assets']['swrlz-engine-v11.552.js']={'sha256':sha(runtime.read_bytes()),'bytes':runtime.stat().st_size}
rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True
rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting geometry and clean runtime browser checks']}
(T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
out=Path('geometry-evidence');out.mkdir(exist_ok=True)
report['sceneSha256']=sha(new);report['skinSha256']=sha(old[P])
(out/'geometry.json').write_text(json.dumps(report,indent=2))
(out/'SYNTHIA-SE575.swyrl.json').write_bytes(new)
print('SE575_HEAD_QA',json.dumps(report))
