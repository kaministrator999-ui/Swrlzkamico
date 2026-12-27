#!/usr/bin/env python3
"""Private B14 pinned geometry/collision survey supporting the local-only corridor mask."""
import sys,zipfile,json,hashlib
import numpy as np
town,collision=sys.argv[1:3]
assert hashlib.sha256(open(town,'rb').read()).hexdigest()=='7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0'
assert hashlib.sha256(open(collision,'rb').read()).hexdigest()=='990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715'
with zipfile.ZipFile(town) as z: d=json.loads(z.read('Act-I-Lanternreach-B14-R03.json'))
mapping={}
for p in d['parts']:
 if p['id'] in ('lanternreach-b04-ground-08','lanternreach-b04-ground-12','lanternreach-b14-cinderwood-scenery-apron-west','lanternreach-b14-cinderwood-scenery-apron-east'):
  assert p['rotation']==[0,0,0] and p['scale']==[1,1,1]
  a=np.array(p['topologyMesh']['positions']).reshape(-1,3)+p['position'];uv=np.array(p['topologyMesh']['uvs']).reshape(-1,2)
  x0=-90 if p['id'].endswith('08') or p['id'].endswith('west') else 0
  expected=np.stack([(a[:,0]-x0)/90,abs(156-a[:,2])/78],axis=1)
  err=float(np.max(np.abs(uv-expected))); assert err<1e-5
  mapping[p['id']]={'vertices':len(a),'max_uv_error':err,'bounds':[a.min(0).tolist(),a.max(0).tolist()]}
assert len(mapping)==4
with open(collision) as f:c=json.load(f)
p=next(p for p in c['parts'] if p['id']=='lanternreach-b02-col-edge-4-01')
assert p['id'] in c['gameplayLayout']['walkability']['parts']['barriers']
assert p['rotation']==[0,0,0]
a=np.array(p['topologyMesh']['positions']).reshape(-1,3)*p['scale']+p['position']
m=a[(a[:,2]>=128)&(a[:,2]<=157)&(np.abs(a[:,0])<10)]
assert len(m)==336
assert np.min(np.abs(m[:,0]))>4.0
print(json.dumps({'mapping':mapping,'surveyed_barrier_vertices':len(m),'barrier_bounds':[m.min(0).tolist(),m.max(0).tolist()],'minimum_abs_curb_x':float(np.min(np.abs(m[:,0]))),'forced_full_width_half_m':4.0,'outer_feather_half_m':4.55,'longitudinal_full_start_z':132,'longitudinal_feather_start_z':128,'scope_z':156,'note':'Core stays inside authored curb envelope; feather tapers near irregular curb ends. Applies only to ground and apron materials.'},indent=2))
