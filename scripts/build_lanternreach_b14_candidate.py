#!/usr/bin/env python3
"""Independent B14 R03 source review. Requires exact sealed runtime; no staging."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;MODULE='swrlz-engine-v11.552.js'
FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
from patch_lanternreach_b14 import PIN,COLLISION_SHA
def rec(p):
 data=p.read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--expected-js',required=True);p.add_argument('--expected-html',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and src not in out.parents and not out.exists()
 m=json.loads((src/'manifest.json').read_text());assets=m['assets'];overlay=src/'overlay'
 assert m['qaOnly'] is False and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert m['emberfallStageCohesion']['revision']=='SE635' and m['lanternreachLandscapePlay']['revision']=='SE633' and not any(k in m for k in ('lanternreachCivic','lanternreachBridge','lanternreachB14'))
 assert set(assets)==FIXED and all(rec(overlay/k)==v for k,v in assets.items())
 assert assets[MODULE]['sha256']==a.expected_js and assets['modeler.html']['sha256']==a.expected_html and assets['index.html']==assets['modeler.html']
 out.mkdir();subprocess.run([sys.executable,str(HERE/'patch_lanternreach_b14.py'),str(overlay),str(out/'overlay')],check=True)
 result={k:rec(out/'overlay'/k) for k in FIXED};assert result['index.html']==result['modeler.html'] and all(result[k]==assets[k] for k in result if k.startswith('assets/'))
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 subprocess.run(['node',str(HERE/'test_lanternreach_b14_refs.cjs'),str(overlay),str(out/'overlay')],check=True)
 subprocess.run(['node',str(HERE/'test_lanternreach_b14_menu_preservation.cjs'),str(overlay),str(out/'overlay')],check=True)
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['Independent B14 native/browser QA pending']}
 assert result[MODULE]['sha256']=='ea627cb6c4f2043daa81a8e464800cef161db877f6947573991c4e18eeb69349' and result['modeler.html']['sha256']=='fdf0120d24f24e7d39b4e1acbf0569c4bab9502c87ab314f4292c2c951ded139';m['qaOnly']=True;m['assets']=result;m['lanternreachB14']={'revision':'B14-review','scope':'Independent B14 R03 default solo Nyx/Aeloria, v14/v15, unchanged B09/B11 fallback and old v1-v7, no held B13/civic. Visual scenery only, original collision/portal/spawn retained. Review only.','baseline':assets,'candidate':result,'patch':rec(HERE/'patch_lanternreach_b14.py'),'pin':{**PIN,'collisionHash':COLLISION_SHA,'parts':1213,'triangles':880291,'textureGroups':103,'visualSceneryParts':13},'visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('B14 independent candidate',json.dumps(result))
if __name__=='__main__':main()
