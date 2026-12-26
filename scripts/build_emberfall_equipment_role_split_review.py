"""Source-only, non-releasable review build of the separate equipment roles."""
import argparse,hashlib,json
from pathlib import Path
from patch_emberfall_equipment_role_split import apply
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js'
FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
 b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);p.add_argument('--pins',type=Path,default=Path(__file__).with_name('emberfall_equipment_starter_pins_review.json'));a=p.parse_args()
src=a.source.resolve();dst=a.output.resolve();assert not dst.exists() and src!=dst
base=json.loads((src/'manifest.json').read_text());assert base['qaOnly'] is False and base['emberfallStageCohesion']['revision']=='SE635'
assert base['assets'][MODULE]['sha256']=='6bb66bb2ef87638ca3c62b7484fd0a728e9999429a61176db5462e78d2581e18' and base['assets']['modeler.html']['sha256']=='e0eaac4fcb5cde2fb926ee615d0e255525558ad8aa19eb88f657f72c3955675b'
assert all(rec(src/'overlay'/f)==d for f,d in base['assets'].items()) and set(base['assets'])==FIXED
pins=json.loads(a.pins.read_text());assert pins['reviewOnly'] is True
apply(src/'overlay',dst/'overlay',pins['aeloria'],pins['nyx'],pins['nyxShowcase'],pins['nyxMenuIdle'],pins['nyxMenuIntro'])
assets={k:rec(dst/'overlay'/k) for k in FIXED}
assert assets[MODULE]['sha256']==pins['expectedRuntime']['js'] and assets['modeler.html']['sha256']==pins['expectedRuntime']['html']
assert assets['index.html']==assets['modeler.html'] and all(assets[k]==base['assets'][k] for k in FIXED if k.endswith('.mjs')) and set(f.relative_to(dst/'overlay').as_posix() for f in (dst/'overlay').rglob('*') if f.is_file())==FIXED
base['priorBrowserReceipt']=base['browserReceipt'];base['browserReceipt']={'realStarterCard':False,'errors':['Equipment role split review-only; no actual final starter game test or deployment authorization.']}
base['emberfallEquipmentRoleSplitReview']={'reviewOnly':True,'baseline':base['assets'],'candidate':assets,'patch':rec(Path(__file__).with_name('patch_emberfall_equipment_role_split.py')),'pins':rec(a.pins),'scope':'Source/unit QA only. Nyx R03 starter remains under visual grip review; revised atomic R03 showcase trio is verified. No deploy or stage permission.'};base['assets']=assets;base['qaOnly']=True
(dst/'manifest.json').write_text(json.dumps(base,indent=2)+'\n')
print('SOURCE-ONLY EQUIPMENT ROLE SPLIT REVIEW',json.dumps(assets))
