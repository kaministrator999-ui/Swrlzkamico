#!/usr/bin/env python3
"""Review-only viewport-edge gear and 60-cell backpack from R04."""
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
        subprocess.run(['python',str(HERE/'build_emberfall_hero_inventory_r04_review.py'),'--source',str(a.source),'--output',str(base)],check=True)
        m=json.loads((base/'manifest.json').read_text());prior=m['assets'];assert m['qaOnly'] and prior[MODULE]['sha256']=='2ede81dbeb0844d1e6c1ba12cf86cb4a509ab0da11511053dc69157dcabeab04' and prior['modeler.html']['sha256']=='1de7ec6804d09828a21d33e94ca67e8776bde72e934a2564648acb66137ee636'
        out.mkdir();subprocess.run(['python',str(HERE/'patch_lanternreach_hero_inventory_r05.py'),str(base/'overlay'),str(out/'overlay')],check=True)
        assets={f:rec(out/'overlay'/f) for f in FIXED};assert assets[MODULE]['sha256']=='514f14bb50d11b2131e2af0f70c21fddf448b6aa192089161eed3e8c92ae1d54' and assets['modeler.html']['sha256']=='f543fe465c6146b0ccc770f01820a4b99ffcf1e7d3bd84ead229d7d54ba6b99a'
        assert assets['index.html']==assets['modeler.html'] and all(assets[k]==prior[k] for k in FIXED if k.endswith('.mjs'))
        s=(base/'overlay'/MODULE).read_text();t=(out/'overlay'/MODULE).read_text()
        for start,end in [('const EF_LANTERNREACH_CAMERA','function ef194PointerPoint'),('function ef194StickInput','function ef194InstallStick'),('function ef630CreateMenuVisual','(function ef628GameMenu')]:assert region(s,start,end)==region(t,start,end),start
        m['assets']=assets;m['heroInventoryR05']={'reviewOnly':True,'baseline':prior,'candidate':assets,'patches':{k:rec(HERE/k) for k in ('lanternreach_hero_inventory_r05.css','patch_lanternreach_hero_inventory_r05.py')},'scope':'Actual native hero inspection, original empty gear slot icons, 60 square preview cells with equipment flanking the native viewport; no item placement, equipment or combat mechanics, no stage/deploy.'}
        (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('INVENTORY R05 SOURCE-ONLY REVIEW',json.dumps(assets))
if __name__=='__main__':main()
