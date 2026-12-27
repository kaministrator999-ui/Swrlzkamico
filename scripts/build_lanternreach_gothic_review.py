#!/usr/bin/env python3
"""Build the held original gothic material/scenery review from exact #627, never deploy."""
import argparse, hashlib, json, shutil, subprocess, sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
JS='swrlz-engine-v11.552.js'
INPUT='5b0bddbbc381667912997f940dfec117812a17489b245b80ffa8268b479b5bef'
STAGES=[
 ('patch_lanternreach_gothic_r01.py','41d4bbba71e892d68fbab495464d452e4c849389fd514adbfd4b162a1f7dea09'),
 ('refine_lanternreach_gothic_r02.py','ea23a7b7d1b70b11514d805f5e042cf6a33bffb8924906480c73b6a717c2da03'),
 ('refine_lanternreach_gothic_r03.py','8e09b897c5727b42ea78195908170aa8c7cc0bfcd16d7c1ad74e51e73a239437')]
PINS={'index.html':'90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3','modeler.html':'90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3',JS:INPUT,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2','assets/models/webxr-touch-v3/left.json':'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7','assets/models/webxr-touch-v3/right.json':'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8','assets/models/webxr-touch-v3/LICENSE.md':'463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 base=a.base.resolve();out=a.output.resolve();assert not out.exists() and '.deploy' not in out.parts and not out.is_relative_to(base)
 assert all(SHA((base/r).read_bytes())==h for r,h in PINS.items())
 out.mkdir(parents=True);overlay=out/'overlay'
 for r in PINS:
  q=overlay/r;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(base/r,q)
 with tempfile.TemporaryDirectory() as tmp:
  src=base/JS
  for i,(script,hash) in enumerate(STAGES):
   dst=Path(tmp)/f'candidate-{i}.js';subprocess.run([sys.executable,str(HERE/script),str(src),str(dst)],check=True)
   assert SHA(dst.read_bytes())==hash;subprocess.run(['node','--check',str(dst)],check=True);src=dst
  shutil.copyfile(src,overlay/JS)
 assert SHA((overlay/JS).read_bytes())==STAGES[-1][1]
 b=(base/JS).read_text();c=(overlay/JS).read_text();start='function efNativeActorVisual(THREE, document, options={}) {';end='function dispose(){disposed=true;root.removeFromParent();'
 assert b[:b.index(start)]==c[:c.index(start)]
 b=b[b.index(end):];c=c[c.index(end):]
 c=c.replace('const townBudget=(bridgePass?176:96)*1024*1024;','const townBudget=(bridgePass?170:96)*1024*1024;').replace('townTextures.gothicReport?.textureMaps!==6||','').replace('const p=hero.root.position,old=p.clone();town.updateGothicLights?.(p);','const p=hero.root.position,old=p.clone();')
 assert b==c,'Unexpected source change outside B14 material/scenery renderer, budget, or local light follow'
 info={'schema':'lanternreach-original-gothic-review-r03','qaOnly':True,'deploymentApproved':False,'baseReview':'73e0d330fdb562b006154d8d67cc8911c031f6d8','assets':{r:{'sha256':SHA((overlay/r).read_bytes()),'bytes':(overlay/r).stat().st_size} for r in PINS}}
 (out/'manifest.json').write_text(json.dumps(info,indent=2)+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':main()
