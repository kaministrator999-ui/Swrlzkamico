#!/usr/bin/env python3
"""Build held source-only B14 town texture review against sealed #625; never deploy."""
import argparse, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE='81f4de524842be61a5f3af6bfad5666c2aacbe83'
JS='swrlz-engine-v11.552.js'
INPUT='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
INTERMEDIATE='fcd422ce45df6b9489390d79a40db4ca7c21a1466a9b47a34b6534d175de6495'
OUTPUT='5b0bddbbc381667912997f940dfec117812a17489b245b80ffa8268b479b5bef'
PINS={'index.html':'90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3','modeler.html':'90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3',JS:INPUT,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2','assets/models/webxr-touch-v3/left.json':'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7','assets/models/webxr-touch-v3/right.json':'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8','assets/models/webxr-touch-v3/LICENSE.md':'463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload/overlay');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 base=a.base.resolve();out=a.output.resolve()
 assert not out.exists() and '.deploy' not in out.parts and not out.is_relative_to(base)
 assert all(SHA((base/r).read_bytes())==s for r,s in PINS.items())
 out.mkdir(parents=True);overlay=out/'overlay'
 for r in PINS:
  q=overlay/r;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(base/r,q)
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp)/'r1.js'
  subprocess.run([sys.executable,str(HERE/'patch_lanternreach_b14_town_texture_r01.py'),str(base/JS),str(tmp)],check=True)
  assert SHA(tmp.read_bytes())==INTERMEDIATE
  subprocess.run([sys.executable,str(HERE/'patch_lanternreach_b14_town_motifs_r01.py'),str(tmp),str(overlay/JS)],check=True)
 assert SHA((overlay/JS).read_bytes())==OUTPUT
 subprocess.run(['node','--check',str(overlay/JS)],check=True)
 # Geometry/rig, editor, gameplay, UI, camera/VR, and old project functionality
 # remain byte-identical outside one renderer function and one budget/validation block.
 b=(base/JS).read_text();c=(overlay/JS).read_text()
 start='function efNativeActorVisual(THREE, document, options={}) {';end='function dispose(){disposed=true;root.removeFromParent();'
 i=b.index(start);j=c.index(start);assert b[:i]==c[:j]
 b=b[b.index(end,i):];c=c[c.index(end,j):]
 c=c.replace('const townBudget=(bridgePass?170:96)*1024*1024;','const townBudget=(bridgePass?120:96)*1024*1024;').replace('townTextures.arrivalStrips!==2||townTextures.townDetailParts!==16||townTextures.groupBudget>townBudget','townTextures.arrivalStrips!==2||townTextures.groupBudget>townBudget')
 assert b==c
 info={'schema':'lanternreach-b14-town-texture-review-v1','qaOnly':True,'deploymentApproved':False,'base':BASE,'assets':{r:{'sha256':SHA((overlay/r).read_bytes()),'bytes':(overlay/r).stat().st_size} for r in PINS}}
 (out/'manifest.json').write_text(json.dumps(info,indent=2)+'\n');print(json.dumps(info,indent=2))
if __name__=='__main__':main()
