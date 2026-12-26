#!/usr/bin/env python3
"""Source-only review of equipment roles + hero panels on sealed B14 SE636."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
from patch_emberfall_equipment_role_split_b14 import apply
from patch_lanternreach_hero_panels import patch_runtime,patch_html
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js'
FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
 b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
q=argparse.ArgumentParser();q.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');q.add_argument('--output',type=Path,required=True);q.add_argument('--pins',type=Path,default=Path(__file__).with_name('emberfall_equipment_panels_b14_pins_review.json'));a=q.parse_args()
src,dst=a.source.resolve(),a.output.resolve();assert src!=dst and not dst.exists()
base=json.loads((src/'manifest.json').read_text());assert base['qaOnly'] is False
pins=json.loads(a.pins.read_text());assert pins['reviewOnly'] is True and pins['baseline']['revision']=='SE636'
assert base['assets'][MODULE]['sha256']==pins['baseline']['js']=='ea627cb6c4f2043daa81a8e464800cef161db877f6947573991c4e18eeb69349'
assert base['assets']['modeler.html']['sha256']==pins['baseline']['html']=='fdf0120d24f24e7d39b4e1acbf0569c4bab9502c87ab314f4292c2c951ded139'
assert set(base['assets'])==FIXED and all(rec(src/'overlay'/f)==d for f,d in base['assets'].items())
apply(src/'overlay',dst/'overlay',pins['aeloria'],pins['nyx'],pins['nyxShowcase'],pins['nyxMenuIdle'],pins['nyxMenuIntro'])
j=dst/'overlay'/MODULE;j.write_text(patch_runtime(j.read_text()))
for name in ('index.html','modeler.html'):
 h=dst/'overlay'/name;h.write_text(patch_html(h.read_text()))
assets={k:rec(dst/'overlay'/k) for k in FIXED}
if 'expectedRuntime' in pins:assert assets[MODULE]['sha256']==pins['expectedRuntime']['js'] and assets['modeler.html']['sha256']==pins['expectedRuntime']['html']
assert assets['index.html']==assets['modeler.html'] and all(assets[k]==base['assets'][k] for k in FIXED if k.endswith('.mjs')) and set(f.relative_to(dst/'overlay').as_posix() for f in (dst/'overlay').rglob('*') if f.is_file())==FIXED
base['priorBrowserReceipt']=base['browserReceipt'];base['browserReceipt']={'realStarterCard':False,'errors':['Combined source-only review: actual final combined native tests and staging approval pending.']}
here=Path(__file__).resolve().parent
base['emberfallEquipmentPanelsReview']={'reviewOnly':True,'baseline':base['assets'],'candidate':assets,'patches':{k:rec(here/k) for k in ('patch_emberfall_equipment_role_split_b14.py','patch_lanternreach_hero_panels.py','lanternreach_hero_panels.js','lanternreach_hero_panels.css')},'pins':rec(a.pins),'scope':'Source review only; no stage or deployment permission.'}
base['assets']=assets;base['qaOnly']=True
(dst/'manifest.json').write_text(json.dumps(base,indent=2)+'\n')
print('SOURCE-ONLY COMBINED REVIEW',json.dumps(assets))
