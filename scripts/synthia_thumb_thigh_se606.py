"""SE606: symmetric thumb sculpt and opposition, rigid thigh plate attachments."""
import numpy as np
from collections import Counter
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def refine(scene):
 a=scene['project']['modelAtelier'];part=a['parts'][0];m=part['topologyMesh'];rig=a['rigging'];skin=part['skinning'];p=np.array(m['positions']).reshape(-1,3);f=np.array(m['indices']).reshape(-1,3);ix=np.array(skin['indices']).reshape(-1,4);w=np.array(skin['weights']).reshape(-1,4);ids={b['id']:i for i,b in enumerate(rig['bones'])}
 assert len(p)==8880 and len(f)==15302 and len(ids)==44
 X=np.abs(p[:,0]);Y=p[:,1];Z=p[:,2];center=np.stack([X,3.61-(X-2.337)*.425,.063+(X-2.337)*.60],1);u=np.stack([X,Y,Z],1);rad=u-center;mask=smooth((X-2.337)/.050)*smooth((Z-.035)/.035)*smooth((3.65-Y)/.035)*(np.arange(len(p))<6763)
 # Broaden both thumbs, reduce splay and taper continuously into the original palm.
 out=u.copy();out[:,1]+=mask*(rad[:,1]*.25+.023*smooth((X-2.337)/.15));out[:,2]+=mask*(rad[:,2]*.25-.019*smooth((X-2.337)/.15));out[:,0]-=mask*.012*smooth((X-2.337)/.15);out[:,0]*=np.sign(p[:,0]);q=np.round(out,6)
 assert np.array_equal(q[mask==0],p[mask==0]);changed=np.any(q!=p,axis=1)
 weightRows=0
 for side,sign in [('neg',-1),('pos',1)]:
  prox=ids['thumb_prox_'+side];dist=ids['thumb_dist_'+side];hand=ids['hand_'+side];thigh=ids['thigh_'+side]
  selected=(p[:,0]*sign>2.337)&(mask>0)&((ix[:,0]==prox)|(ix[:,0]==dist))
  t=smooth((X[selected]-2.337)/.062);d=smooth((X[selected]-2.385)/.067);v=np.stack([1-t,t*(1-d),t*d,np.zeros_like(t)],1)
  ix[selected]=[hand,prox,dist,0];w[selected]=v;weightRows+=int(selected.sum())
  # Exact 40-vertex rigid components verified by the SE600 inventory.
  start=7645 if side=='neg' else 8302;plate=np.arange(start,start+40)
  assert np.all(ix[plate,0]==ids['pelvis']) and np.all(w[plate,0]==1) and np.all(p[plate,0]*sign>.4)
  ix[plate]=[thigh,0,0,0];w[plate]=[1,0,0,0]
  b=rig['bones'][dist];b['rest']=[sign*2.414,3.589,.108]
  for env in rig['envelopes']:
   if env['bone']==b['id']:env['center']=b['rest'][:]
  # Unlike the four fingers, a thumb opposes across the palm, not away from it.
  def fix_pose(pose):
   for name in ['thumb_prox_','thumb_dist_']:
    k=name+side
    if k in pose:
     v=pose[k];curl=abs(v[2]);pose[k]=[0,sign*curl*.65,sign*curl*.65]
  for clip in rig['clips'].values():
   for frame in clip['timeline']:fix_pose(frame['pose'])
  for frame in rig['timeline']:fix_pose(frame['pose'])
  fix_pose(rig['pose'])
 _,inv=np.unique(p,axis=0,return_inverse=True);_,first=np.unique(inv,return_index=True)
 assert np.array_equal(q,q[first[inv]]) and np.array_equal(ix,ix[first[inv]]) and np.allclose(w,w[first[inv]])
 n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);nn=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]);area=np.linalg.norm(n,axis=1);area2=np.linalg.norm(nn,axis=1);ratio=area2/area;cos=(n*nn).sum(1)/(area*area2)
 assert ratio.min()>.70 and ratio.max()<1.65 and cos.min()>.75,(ratio.min(),ratio.max(),cos.min())
 assert np.allclose(w.sum(1),1) and len(np.unique(q,axis=0))==7707
 def edge_counts(v):return Counter(tuple(sorted((tuple(v[i]),tuple(v[j])))) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
 edges=edge_counts(q);assert len(edges)==22953 and set(edges.values())=={2}
 m['positions']=q.flatten().tolist();skin['indices']=ix.flatten().tolist();skin['weights']=np.round(w,8).flatten().tolist()
 return dict(changedVertices=int(changed.sum()),thumbWeightRows=weightRows,thighArmorVertices=80,minAreaRatio=float(ratio.min()),maxAreaRatio=float(ratio.max()),minNormalCosine=float(cos.min()),maxDisplacement=float(np.linalg.norm(q-p,axis=1).max()),closedEdges=len(edges))
