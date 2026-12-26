#!/usr/bin/env python3
"""Build a QA-only B13 solo overlay from the exact sealed SE628 baseline, never publish."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys
from patch_lanternreach_bridge import PIN,COLLISION_SHA,MODULE
ROOT=Path(__file__).resolve().parents[1]
EXPECTED={
 'modeler.html':'a3eaa6164388b3973a558c61dbac1a28d19de3955eca4c24b528f9debd6ac91a',
 'index.html':'a3eaa6164388b3973a558c61dbac1a28d19de3955eca4c24b528f9debd6ac91a',
 MODULE:'4d8cef1f169eae2364637587080a46296c0c5056315ba44da674dd8c35581cf2',
 'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a',
 'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2'
}
def record(p):
 d=p.read_bytes();return {'sha256':hashlib.sha256(d).hexdigest(),'bytes':len(d)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text())
 assert m.get('qaOnly') is False and m.get('emberfallMainMenu',{}).get('revision')=='SE628'
 assert set(m['assets'])==set(EXPECTED)
 assert all(record(src/'overlay'/k)==m['assets'][k] and m['assets'][k]['sha256']==v for k,v in EXPECTED.items())
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 out.mkdir();patch=Path(__file__).with_name('patch_lanternreach_bridge.py')
 subprocess.run([sys.executable,str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
 assets={k:record(out/'overlay'/k) for k in EXPECTED}
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==set(EXPECTED)
 assert assets['index.html']==assets['modeler.html'];assert all(assets[k]==m['assets'][k] for k in EXPECTED if k.startswith('assets/'))
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['B13 standalone source candidate browser QA pending']}
 m['qaOnly']=True;m['lanternreachBridge']={'scope':'B13 R2 solo Nyx/Aeloria defaults, v12/v13 only; B11/B09 explicit fallback; v1-v7 unchanged; civic deferred.','baseline':m['assets'],'candidate':assets,'pin':{**PIN,'collisionHash':COLLISION_SHA,'parts':1200,'triangles':876004,'textureGroups':103},'visualApproval':False}
 m['assets']=assets;(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 subprocess.run(['node',str(Path(__file__).with_name('test_lanternreach_bridge_refs.cjs')),str(src/'overlay'),str(out/'overlay')],check=True)
 print('B13 solo QA-only source candidate built; browser and combined QA required before promotion.')
if __name__=='__main__':main()
