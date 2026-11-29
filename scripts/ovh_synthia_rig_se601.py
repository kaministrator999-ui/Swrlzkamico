#!/usr/bin/env python3
"""Synthia native humanoid rig, using existing §E explicit four-weight schema."""
import json, hashlib, math, os, copy
from pathlib import Path
import numpy as np
from synthia_pre_rig_inventory import inventory
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def smooth(x): x=float(np.clip(x,0,1));return x*x*(3-2*x)
def blend(a,b,t):
 d={}
 for k,v in a.items():d[k]=d.get(k,0)+v*(1-t)
 for k,v in b.items():d[k]=d.get(k,0)+v*t
 return d
def one(b):return {b:1.}
def build(scene):
 a=scene['project']['modelAtelier'];part=a['parts'][0];m=part['topologyMesh']
 p=np.asarray(m['positions']).reshape(-1,3);f=np.asarray(m['indices']).reshape(-1,3)
 info=inventory(scene);bones=[]
 def add(id,label,parent,rest):bones.append(dict(id=id,label=label,parent=parent,rest=list(rest)))
 add('root','Root',None,[0,0,0]);add('pelvis','Pelvis','root',[0,2.22,0]);add('spine','Spine','pelvis',[0,2.73,0]);add('chest','Chest','spine',[0,3.32,0]);add('neck','Neck','chest',[0,4.00,0]);add('head','Head','neck',[0,4.22,0])
 fingers={'thumb':([2.315,3.63,.066],[2.418,3.58,.115],[2.50,3.54,.15]),'index':([2.34,3.676,.055],[2.435,3.68,.063],[2.524,3.683,.068]),'middle':([2.35,3.68,.012],[2.458,3.683,.013],[2.561,3.686,.013]),'ring':([2.35,3.679,-.035],[2.46,3.682,-.038],[2.565,3.686,-.04]),'pinky':([2.34,3.675,-.075],[2.428,3.678,-.086],[2.523,3.682,-.09])}
 for sign,side in [(-1,'neg'),(1,'pos')]:
  def loc(x,y,z):return [sign*x,y,z]
  def b(name,parent,rest):add(name+'_'+side,name.replace('_',' ').title()+' '+('−X' if sign<0 else '+X'),parent,loc(*rest))
  b('clavicle','chest',[.12,3.69,0]);b('upper_arm','clavicle_'+side,[.54,3.65,0]);b('forearm','upper_arm_'+side,[1.39,3.65,0]);b('hand','forearm_'+side,[2.10,3.65,0])
  b('thigh','pelvis',[.30,2.14,0]);b('shin','thigh_'+side,[.32,1.29,0]);b('foot','shin_'+side,[.326,.39,0])
  for name,(base,mid,tip) in fingers.items():
   b(name+'_prox','hand_'+side,base);b(name+'_dist',name+'_prox_'+side,mid)
 ids={b['id']:i for i,b in enumerate(bones)};assert len(bones)==40
 def chain(y,lower,upper,center,width):return blend(one(lower),one(upper),smooth((y-center+width)/(2*width)))
 def torso(y):
  if y<2.75:return chain(y,'pelvis','spine',2.60,.20)
  if y<3.65:return chain(y,'spine','chest',3.12,.29)
  if y<4.16:return chain(y,'chest','neck',3.99,.14)
  return chain(y,'neck','head',4.21,.075)
 def digit(x,y,z,side):
  pt=np.array([x,y,z]);candidates=[]
  for name,(base,mid,tip) in fingers.items():
   base,mid,tip=map(np.array,(base,mid,tip))
   v=tip-base;t=float(np.clip((pt-base)@v/(v@v),0,1));d=np.linalg.norm(pt-(base+t*v))
   candidates.append((d,name,base,mid,tip))
  _,name,base,mid,tip=min(candidates,key=lambda v:v[0])
  v=tip-base;t=float((pt-base)@v/(v@v));joint=float((mid-base)@v/(v@v))
  w=blend(one(name+'_prox_'+side),one(name+'_dist_'+side),smooth((t-joint+.20)/.40))
  return blend(one('hand_'+side),w,smooth((t+.10)/.38))
 def body(pt):
  x,y,z=map(float,pt);X=abs(x);side='pos' if x>=0 else 'neg'
  if y<2.40:
   leg=chain(y,'foot_'+side,'shin_'+side,.39,.12) if y<.8 else chain(y,'shin_'+side,'thigh_'+side,1.29,.18)
   return blend(leg,one('pelvis'),smooth((y-1.96)/.44))
  core=torso(y)
  if y<3.25 or X<.36:return core
  if X<.76:
   arm=blend(one('clavicle_'+side),one('upper_arm_'+side),smooth((X-.42)/.34))
   return blend(core,arm,smooth((X-.36)/.27))
  if X<1.75:return chain(X,'upper_arm_'+side,'forearm_'+side,1.39,.18)
  if X<2.31:return chain(X,'forearm_'+side,'hand_'+side,2.10,.13)
  return digit(X,y,z,side)
 def attachment(c):
  n=c['name'];side='neg' if n.startswith('negative_X') else 'pos'
  if 'ear_' in n or 'eye_lens' in n or 'crown' in n or 'forehead' in n:return 'head'
  if 'shoulder' in n:return 'upper_arm_'+side
  if 'forearm' in n:return 'forearm_'+side
  if 'knee' in n:return 'shin_'+side
  if 'hip_side' in n:return 'pelvis'
  if 'boot_sole' in n:return 'foot_'+side
  if 'ankle_ring' in n:return 'shin_'+side
  if 'neck_ring' in n:return 'neck'
  if 'chest_core' in n:return 'chest'
  if 'belt' in n:return 'pelvis'
  raise ValueError(n)
 ix=np.zeros((len(p),4),dtype=int);w=np.zeros((len(p),4));assigned=np.zeros(len(p),bool)
 for c in info['components']:
  for i in c['vertexIndices']:
   d=body(p[i]) if not c['rigidCandidate'] else one(attachment(c))
   items=sorted(((k,v) for k,v in d.items() if v>1e-8),key=lambda kv:(-kv[1],kv[0]))[:4]
   for j,(k,v) in enumerate(items):ix[i,j]=ids[k];w[i,j]=v
   w[i]/=w[i].sum();assigned[i]=True
 assert assigned.all() and np.allclose(w.sum(1),1)
 for group in info['coincidentVertexGroups']:
  assert np.all(ix[group]==ix[group[0]]) and np.allclose(w[group],w[group[0]])
 for c in info['components']:
  if c['rigidCandidate']:assert np.all(w[c['vertexIndices'],0]==1)
 assert len(set(ix[w>1e-6]))>=len(bones)-1
 pose={'upper_arm_pos':[0,0,-.50],'upper_arm_neg':[0,0,.50],'forearm_pos':[0,-.65,0],'forearm_neg':[0,.65,0],'head':[0,.18,0]}
 for side,sign in [('pos',-1),('neg',1)]:
  for name in fingers:
   pose[name+'_prox_'+side]=[0,0,sign*.45];pose[name+'_dist_'+side]=[0,0,sign*.40]
 tl=[dict(time=0,pose={}),dict(time=1,pose=pose),dict(time=2,pose={})]
 rig=dict(schema='swyrl-cloth-skin-v1',algorithm='linear-blend-4',targetPartId=part['id'],bones=bones,envelopes=[dict(bone=b['id'],center=b['rest'],radii=[.25,.25,.25],strength=0.) for b in bones],duration=2,loop=True,pose={},timeline=tl,activeClip='inspection',clips={'inspection':dict(label='Inspection · ready stance and grip',duration=2,loop=True,timeline=copy.deepcopy(tl))})
 part['skinning']=dict(schema='swyrl-explicit-skin-v1',indices=ix.flatten().tolist(),weights=np.round(w,8).flatten().tolist());a['rigging']=rig
 return dict(bones=len(bones),vertices=len(p),rigidComponents=33,coincidentGroups=len(info['coincidentVertexGroups']),maxWeightError=float(np.max(abs(w.sum(1)-1))),boneCoverage={k:int(np.count_nonzero((ix==i)&(w>1e-6))) for k,i in ids.items()})
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='201a524e7730a9b5bc0be2e774fd639608a69d706639f5c5647606cdb478e6dd'
 assert sha(old[P])=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 scene=json.loads(old[S]);report=build(scene);original=json.loads(old[S]);check=copy.deepcopy(scene)
 check['project']['modelAtelier'].pop('rigging');check['project']['modelAtelier']['parts'][0].pop('skinning');assert check==original
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 (R/'overlay'/S).write_bytes(new)
 up=R/'manifest.json';u=json.loads(up.read_text());u['assets']={k:dict(baselineGitBlobSha1=blob(old[k]),sha256=sha(new if k==S else old[k]),bytes=len(new if k==S else old[k])) for k in old};u.pop('unchangedAssets',None);u.update(candidate='se601-synthia-native-rig',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 mp=T/'manifest.json';rt=json.loads(mp.read_text());path=T/'overlay/swrlz-engine-v11.552.js';clean=path.read_bytes()
 assert not rt['qaOnly'] and sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']=='a005cf0dc925d2e863f626968ac6994128ed2b54cbde753c0a761289f7bf64d1'
 out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 s=clean.decode();marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';assert s.count(marker)==1
 inner='function atelierViewRebuild(){';assert s.count(inner)==1
 s=s.replace(inner,Path('scripts/ovh_synthia_rig_fixture_inner_se601.js').read_text()+'\n'+inner,1)
 path.write_text(s.replace(marker,Path('scripts/ovh_synthia_rig_fixture_se601.js').read_text()+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);rt['requiredStarterAssets']=u['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native rig lab tests']};rt['sourceCommit']=os.environ['GITHUB_SHA'];rt['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(rt,indent=2)+'\n')
 (out/'rig-report.json').write_text(json.dumps(report,indent=2));(out/'SYNTHIA-SE601.swyrl.json').write_bytes(new)
 print('SE601_RIG',json.dumps(report))
if __name__=='__main__':main()
