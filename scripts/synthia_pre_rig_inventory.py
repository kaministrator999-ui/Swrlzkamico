#!/usr/bin/env python3
"""Pre-rig inventory for Synthia. No weights or bones are applied.
Coordinates use model X signs, avoiding anatomical left/right ambiguity."""
import hashlib,json
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
def inventory(scene):
 part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
 p=np.array(m['positions']).reshape(-1,3);f=np.array(m['indices']).reshape(-1,3)
 u,inv=np.unique(p,axis=0,return_inverse=True);t=inv[f];parent=list(range(len(u)))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for tri in t:
  for a,b in zip(tri,np.roll(tri,-1)):
   ra,rb=root(a),root(b)
   if ra!=rb:parent[rb]=ra
 groups=defaultdict(list);seams=defaultdict(list)
 for i,k in enumerate(inv):groups[root(k)].append(i);seams[int(k)].append(i)
 order=sorted(groups.values(),key=min)
 # Reviewed component bounds and stable vertex ranges for the current static mesh.
 roles={0:('flexible_body','deform'),6763:('negative_X_ear_housing','head'),6837:('negative_X_ear_core','head'),6879:('negative_X_eye_lens','head'),6921:('brow_crown_trim','head'),6963:('positive_X_ear_housing','head'),7037:('positive_X_ear_core','head'),7079:('positive_X_eye_lens','head'),7163:('forehead_core_housing','head'),7197:('forehead_core','head'),7231:('negative_X_shoulder_shell','upper_arm_negX'),7305:('negative_X_shoulder_trim','upper_arm_negX'),7379:('negative_X_forearm_cuff_outer','forearm_negX'),7470:('negative_X_forearm_cuff_inner','forearm_negX'),7561:('negative_X_knee_housing','knee_pose_review'),7603:('negative_X_knee_core','knee_pose_review'),7645:('negative_X_hip_side_plate','hip_pose_review'),7685:('belt_trim','pelvis'),7727:('negative_X_boot_sole','foot_negX'),7797:('negative_X_ankle_ring','ankle_pose_review'),7888:('positive_X_shoulder_shell','upper_arm_posX'),7962:('positive_X_shoulder_trim','upper_arm_posX'),8036:('positive_X_forearm_cuff_outer','forearm_posX'),8127:('positive_X_forearm_cuff_inner','forearm_posX'),8218:('positive_X_knee_housing','knee_pose_review'),8260:('positive_X_knee_core','knee_pose_review'),8302:('positive_X_hip_side_plate','hip_pose_review'),8384:('positive_X_boot_sole','foot_posX'),8454:('positive_X_ankle_ring','ankle_pose_review'),8545:('neck_ring','neck_pose_review'),8664:('chest_core_housing','chest'),8738:('chest_core','chest'),8812:('belt_core_housing','pelvis'),8846:('belt_core','pelvis')}
 assert len(p)==8880 and len(f)==15302 and len(u)==7707 and len(order)==34
 assert set(map(min,order))==set(roles)
 edge=Counter(tuple(sorted((int(a),int(b)))) for tri in t for a,b in zip(tri,np.roll(tri,-1)))
 assert len(edge)==22953 and set(edge.values())=={2}
 components=[]
 for ix in order:
  name,attachment=roles[min(ix)];q=p[ix]
  # Exact index list, including noncontiguous welded components.
  components.append(dict(name=name,attachmentProposal=attachment,vertexIndices=ix,rigidCandidate=min(ix)!=0,bounds=[q.min(0).tolist(),q.max(0).tolist()]))
 duplicates=[v for v in seams.values() if len(v)>1]
 assert sum(len(v)-1 for v in duplicates)==1173
 topologyDigest=hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return dict(schema='synthia-pre-rig-inventory-v1',topologyDigest=topologyDigest,renderVertices=len(p),weldedVertices=len(u),triangles=len(f),closedEdges=len(edge),components=components,coincidentVertexGroups=duplicates,notes=['Match weights on coincident UV seam copies.','Rigid assignments are proposals, not actual weights.','Test shoulder, knee, hip, ankle and neck armor with flexion before choosing attachment bones.','Boot soles and core/housing pairs should retain rigid relative geometry.'])
if __name__=='__main__':
 import sys
 assert len(sys.argv)==3,'Usage: python inventory.py input.swyrl.json output.json'
 result=inventory(json.loads(Path(sys.argv[1]).read_text()))
 Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
 print('SYNTHIA_PRE_RIG',len(result['components']),len(result['coincidentVertexGroups']),result['topologyDigest'])
