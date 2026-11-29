#!/usr/bin/env python3
"""SE603: localized seam-safe weight smoothing and rigid half-angle armor followers."""
import copy,hashlib,json,os
from pathlib import Path
import numpy as np
from synthia_pre_rig_inventory import inventory
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def sm(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def build(scene):
 a=scene['project']['modelAtelier'];part=a['parts'][0];r=a['rigging'];skin=part['skinning'];m=part['topologyMesh']
 p=np.asarray(m['positions']).reshape(-1,3);f=np.asarray(m['indices']).reshape(-1,3)
 ix=np.array(skin['indices']).reshape(-1,4);w=np.array(skin['weights']).reshape(-1,4);oldix=ix.copy();oldw=w.copy()
 info=inventory(scene);ids={b['id']:i for i,b in enumerate(r['bones'])};assert len(ids)==40
 for side,side_name in [('neg','negative_X'),('pos','positive_X')]:
  for prefix,source,role in [('shoulder_shell','upper_arm','shoulder'),('knee_shell','shin','knee')]:
   b=r['bones'][ids[source+'_'+side]];new=prefix+'_'+side;ids[new]=len(r['bones'])
   r['bones'].append(dict(id=new,label=role.title()+' armor offset '+side,parent=b['parent'],rest=b['rest'][:]))
   r['envelopes'].append(dict(bone=new,center=b['rest'][:],radii=[.25,.25,.25],strength=0.))
   cs=[c for c in info['components'] if c['name'].startswith(side_name+'_'+role)]
   assert len(cs)==2
   for c in cs:
    v=c['vertexIndices'];ix[v]=0;ix[v,0]=ids[new];w[v]=0;w[v,0]=1
 unique,inv=np.unique(p,axis=0,return_inverse=True);first=np.full(len(unique),len(p));np.minimum.at(first,inv,np.arange(len(p)))
 uf=inv[f];edges=np.unique(np.sort(np.concatenate([uf[:,[0,1]],uf[:,[1,2]],uf[:,[2,0]]]),axis=1),axis=0);edges=np.concatenate([edges,edges[:,::-1]])
 degree=np.bincount(edges[:,0],minlength=len(unique));assert degree.min()>0
 dense=np.zeros((len(unique),len(r['bones'])));np.add.at(dense,(np.arange(len(unique))[:,None],ix[first]),w[first])
 X,Y,Z=unique.T;X=np.abs(X);mask=(first<6763)*sm((X-.25)/.12)*sm((.98-X)/.18)*sm((Y-3.12)/.15)*sm((4.03-Y)/.15)
 for _ in range(10):
  accum=np.zeros_like(dense);np.add.at(accum,edges[:,0],dense[edges[:,1]])
  dense=dense+(accum/degree[:,None]-dense)*mask[:,None]*.6
 changed=mask[inv]>0;dd=dense[inv[changed]];order=np.argsort(-dd,axis=1,kind='stable')[:,:4];val=np.take_along_axis(dd,order,axis=1);val/=val.sum(1)[:,None];ix[changed]=order;w[changed]=val
 for key,c in r['clips'].items():
  if key=='inspection':continue
  for fr in c['timeline']:
   for side,sg in [('neg',-1),('pos',1)]:
    v=fr['pose']['upper_arm_'+side]
    if key=='idle':v[2]=-sg*1.22
    elif key in ('walk','run'):v[2]=-sg*(abs(v[2])+(1.22-.92)*.65)
 assert len(r['bones'])==44 and np.allclose(w.sum(1),1)
 for g in info['coincidentVertexGroups']:assert np.all(ix[g]==ix[g[0]]) and np.allclose(w[g],w[g[0]])
 for c in info['components']:
  if c['rigidCandidate']:assert np.all(w[c['vertexIndices'],0]==1)
 skin['indices']=ix.flatten().tolist();skin['weights']=np.round(w,8).flatten().tolist()
 return dict(bones=44,flexibleVerticesSmoothed=int(changed.sum()),changedWeightRows=int(np.any(ix!=oldix,1).sum()+np.count_nonzero(~np.any(ix!=oldix,1)&np.any(w!=oldw,1))),rigidFollowers=4,seamGroups=len(info['coincidentVertexGroups']))
def main():
 mp=T/'manifest.json';rt=json.loads(mp.read_text());up=R/'manifest.json';u=json.loads(up.read_text())
 assert not rt['qaOnly'] and rt['assets']['swrlz-engine-v11.552.js']['sha256']=='07d53955d62af963d6c113be5876cf3abec397b9cb15c915b929e66c4e861110'
 assert rt['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='c23c3864d9b56d5a3d6ed340ac66a15a19d5c767ef2a1fc348bb3048153c26cd'
 assert sha(old[P])=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 scene=json.loads(old[S]);report=build(scene);prior=json.loads(old[S]);check=copy.deepcopy(scene)
 for v in (check,prior):
  a=v['project']['modelAtelier'];a.pop('rigging');a['parts'][0].pop('skinning')
 assert check==prior
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode();(R/'overlay'/S).write_bytes(new)
 u['assets']={k:dict(baselineGitBlobSha1=blob(old[k]),sha256=sha(new if k==S else old[k]),bytes=len(new if k==S else old[k])) for k in old};u.pop('unchangedAssets',None)
 u.update(candidate='se603-synthia-articulated-armor',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 path=T/'overlay/swrlz-engine-v11.552.js';data=path.read_bytes();assert sha(data)==rt['assets']['swrlz-engine-v11.552.js']['sha256'];s=data.decode()
 anchor='const v=pose?.[b.id]||[0,0,0];se220Bones[b.id]?.rotation.set(...v)'
 replacement='''let v=pose?.[b.id]||[0,0,0];if(se220Rig().targetPartId==="clean-topology-humanoid-base"){const match=/^(shoulder_shell|knee_shell)_(pos|neg)$/.exec(b.id);if(match){const source=(match[1]==="shoulder_shell"?"upper_arm_":"shin_")+match[2];if(se220Bones[source]){const driver=pose?.[source]||[0,0,0];v=v.map((x,i)=>x+driver[i]*.5)}}}se220Bones[b.id]?.rotation.set(...v)'''
 assert s.count(anchor)==1;s=s.replace(anchor,replacement,1)
 clean=s.encode();out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 assert s.count(inner)==s.count(marker)==1
 s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se603.js').read_text()+'\n'+inner,1)
 s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se603.js').read_text()+'\n'+marker,1)
 path.write_text(s);rt['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);rt['requiredStarterAssets']=u['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native armor and animation review']};rt['sourceCommit']=os.environ['GITHUB_SHA'];rt['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(rt,indent=2)+'\n')
 (out/'SYNTHIA-SE603.swyrl.json').write_bytes(new);(out/'animation-build.json').write_text(json.dumps(dict(report=report,scene=sha(new),clean=rt['cleanGeometryRuntime'],fixture=rt['assets']['swrlz-engine-v11.552.js']),indent=2))
 print('SE603_ARMOR_RIG',json.dumps(report))
if __name__=='__main__':main()
