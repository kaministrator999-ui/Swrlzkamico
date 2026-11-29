#!/usr/bin/env python3
"""SE577: fit existing hip armor around actual lateral thigh cross sections."""
import hashlib,json,math,os
from collections import Counter
from pathlib import Path
import numpy as np
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def wrap(mesh):
 p=np.array(mesh['positions'],dtype=float).reshape(-1,3);f=np.array(mesh['indices'],dtype=int).reshape(-1,3)
 assert p.shape==(8880,3) and f.shape==(15302,3)
 body=p[f[(f<6763).all(1)]]
 pads=[np.arange(7645,7685),np.arange(8302,8342)]
 q=p.copy();reports=[]
 def surface(y,s,angle):
  c=np.array([.30,0.]);d=np.array([math.cos(angle),math.sin(angle)])
  a=body[(body[:,:,1].min(1)<=y)&(body[:,:,1].max(1)>=y)].copy();a[:,:,0]*=s
  xyz=a[:,:,[0,2]]-c;plane=xyz[:,:,0]*d[1]-xyz[:,:,1]*d[0]
  hits=[]
  for j,k in ((0,1),(1,2),(2,0)):
   v,w=plane[:,j],plane[:,k];valid=(v*w<=0)&(abs(v-w)>1e-12)
   t=v[valid]/(v[valid]-w[valid]);e=a[valid,j]+t[:,None]*(a[valid,k]-a[valid,j])
   hits.extend(zip(np.flatnonzero(valid),e))
  groups={}
  for i,e in hits:groups.setdefault(i,[]).append(e)
  rr=[]
  for e in groups.values():
   if len(e)<2:continue
   v,w=e[0],e[1]
   if min(v[1],w[1])-1e-8<=y<=max(v[1],w[1])+1e-8 and abs(v[1]-w[1])>1e-12:
    t=(y-v[1])/(w[1]-v[1]);a=v+t*(w-v);r=(a[[0,2]]-c)@d
    if r>0:rr.append(r)
  assert rr,(y,s,angle)
  return max(rr)
 def angle_for(x):return .015-(x-.40)*5.5
 def base_z(x,y):return .16+.03*math.exp(-((y-2.15)/.30)**2)-.06*(x-.32)/.23
 for g,s in zip(pads,(-1,1)):
  a=p[g];assert np.all(a[:,0]*s>0) and a[:,1].min()==1.6 and a[:,1].max()==2.43
  ff=f[np.isin(f,g).all(1)];assert len(ff)==42 and not np.any(np.isin(f,g).any(1)&~np.isin(f,g).all(1))
  mapped={}
  for i in g:
   x,y,z=p[i];key=tuple(p[i]);xx=abs(x);angle=angle_for(xx)
   r=surface(y,s,angle)+.026+(z-base_z(xx,y))*.85
   val=(s*(.30+r*math.cos(angle)),y,r*math.sin(angle));mapped.setdefault(key,val);q[i]=mapped[key]
  clear=[]
  for ids in ff:
   if not np.all(ids<g[0]+8):continue
   for u,v in ((1/3,1/3),(.6,.2),(.2,.6),(.2,.2)):
    X,Y,Z=q[ids[0]]*u+q[ids[1]]*v+q[ids[2]]*(1-u-v);dx=abs(X)-.30;angle=math.atan2(Z,dx)
    clear.append(math.hypot(dx,Z)-surface(Y,s,angle))
  assert min(clear)>.015 and max(clear)<.06
  reports.append(dict(side=s,clearance=float(min(clear)),maxClearance=float(max(clear)),bounds=q[g].min(0).tolist()+q[g].max(0).tolist(),angles=[float(min(angle_for(abs(x)) for x in a[:,0])),float(max(angle_for(abs(x)) for x in a[:,0]))]))
 q=np.round(q,6)
 def incidence(a):return Counter(tuple(sorted((tuple(a[i]),tuple(a[j])))) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
 assert set(incidence(q).values())=={2} and len(incidence(q))==len(incidence(p))==22953
 a=p[f];b=q[f];n=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1);nn=np.linalg.norm(np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=1)
 assert np.all(nn>1e-10)
 assert np.array_equal(p[np.r_[0:7645,7685:8302,8342:8880]],q[np.r_[0:7645,7685:8302,8342:8880]])
 assert np.count_nonzero(np.any(p!=q,axis=1))==80
 for g in pads:
  sel=np.isin(f,g).all(1);assert min(nn[sel]/n[sel])>.5 and max(nn[sel]/n[sel])<1.7
 return q,reports
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='a36dce3a9248285e7cb27882c4862465c680931f81173a5a6ac9626aee729043'
 assert sha(old[P])=='09d51f65c184027837bc02e5ed16960e2bdc3f76dbedff76741087ec6a8e662f'
 assert sha(old[G])=='d50958f0f5450ab06bb194d1fd9bc84fdbfce99904cf13d1c98942e23b549549'
 scene=json.loads(old[S]);mesh=scene['project']['modelAtelier']['parts'][0]['topologyMesh']
 q,reports=wrap(mesh);mesh['positions']=q.reshape(-1).tolist()
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 before=json.loads(old[S]);after=json.loads(new)
 after['project']['modelAtelier']['parts'][0]['topologyMesh']['positions']=before['project']['modelAtelier']['parts'][0]['topologyMesh']['positions']
 assert before==after
 (R/'overlay'/S).write_bytes(new)
 m=json.loads((R/'manifest.json').read_text());m.pop('unchangedAssets',None)
 m['assets']={rel:{'baselineGitBlobSha1':blob(old[rel]),'sha256':sha(data),'bytes':len(data)} for rel,data in {S:new,P:old[P],G:old[G]}.items()}
 m.update(candidate='se577-synthia-lateral-thigh-armor',baselineCommit='0ea12668d04af9b83b1617f64739e341cfab9d2b',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']))
 (R/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 s=clean.decode();assert s.count(marker)==1
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se577.js').read_text()+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']={'sha256':sha(runtime.read_bytes()),'bytes':runtime.stat().st_size}
 rt['requiredStarterAssets']=m['assets'];rt['qaOnly']=True
 rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting lateral armor verification']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(pads=reports,changedVertices=80,closedPhysicalEdges=22953,uvUnchanged=True,skinUnchanged=True,sceneSha256=sha(new))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));print('SE577_ARMOR_QA',json.dumps(result))
if __name__=='__main__':main()
