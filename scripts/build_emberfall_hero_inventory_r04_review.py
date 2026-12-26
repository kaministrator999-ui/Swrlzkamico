#!/usr/bin/env python3
"""Review-only stacked equipment and 60-cell grid from R03."""
import argparse,hashlib,json,subprocess,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;MODULE='swrlz-engine-v11.552.js'
FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    data=p.read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def region(s,a,b):
    i=s.index(a);return s[i:s.index(b,i)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();assert not out.exists()
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)/'combined'
        subprocess.run(['python',str(HERE/'build_emberfall_hero_inventory_r03_review.py'),'--source',str(a.source),'--output',str(base)],check=True)
        m=json.loads((base/'manifest.json').read_text());prior=m['assets'];assert m['qaOnly'] and prior[MODULE]['sha256']=='cbff78c6b723387d388a32b507d186f0f52c2c26d581b0fbf4358d9dea6e61bd' and prior['modeler.html']['sha256']=='80427bf2fc86fd4269c46f1eaa6cebf74753aeefc13a3945e11b4b2c7dfc9af5'
        out.mkdir();subprocess.run(['python',str(HERE/'patch_lanternreach_hero_inventory_r04.py'),str(base/'overlay'),str(out/'overlay')],check=True)
        assets={f:rec(out/'overlay'/f) for f in FIXED};assert assets[MODULE]['sha256']=='2ede81dbeb0844d1e6c1ba12cf86cb4a509ab0da11511053dc69157dcabeab04' and assets['modeler.html']['sha256']=='1de7ec6804d09828a21d33e94ca67e8776bde72e934a2564648acb66137ee636'
        assert assets['index.html']==assets['modeler.html'] and all(assets[k]==prior[k] for k in FIXED if k.endswith('.mjs'))
        s=(base/'overlay'/MODULE).read_text();t=(out/'overlay'/MODULE).read_text()
        for start,end in [('const EF_LANTERNREACH_CAMERA','function ef194PointerPoint'),('function ef194StickInput','function ef194InstallStick'),('function ef630CreateMenuVisual','(function ef628GameMenu')]:assert region(s,start,end)==region(t,start,end),start
        m['assets']=assets;m['heroInventoryR04']={'reviewOnly':True,'baseline':prior,'candidate':assets,'patches':{k:rec(HERE/k) for k in ('lanternreach_hero_inventory_r04.css','patch_lanternreach_hero_inventory_r04.py')},'scope':'Actual native hero inspection, original empty gear slot icons, 60 square preview cells below equipment; no item placement, equipment or combat mechanics, no stage/deploy.'}
        (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('INVENTORY R04 SOURCE-ONLY REVIEW',json.dumps(assets))
if __name__=='__main__':main()
