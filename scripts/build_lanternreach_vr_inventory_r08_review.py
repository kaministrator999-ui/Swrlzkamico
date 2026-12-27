#!/usr/bin/env python3
"""Source-only R08 combined inventory review on top of the exact integrated R07."""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from patch_lanternreach_vr_spatial_r08 import MODULE,R07,patch_runtime
HERE=Path(__file__).resolve().parent
NEW_JS='79ecd3995e274f1281cb4eedbbe676fc8b7aa4b72a5e3b962a77fc8c1ff76791'
CONTROLLER_HASHES={'left.json':'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7','right.json':'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8','LICENSE.md':'463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
CONTROLLER_REL=Path('assets/models/webxr-touch-v3')
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);p.add_argument('--prior-overlay',type=Path);p.add_argument('--controller-assets',type=Path,default=HERE.parent/'projects/swrlz-forge-moba/assets/models/webxr-touch-v3');a=p.parse_args()
    assert not a.output.exists()
    with tempfile.TemporaryDirectory(prefix='lanternreach-vr-inventory-r08-') as tmp:
        held=Path(tmp)/'held'
        if a.prior_overlay:
            source=a.prior_overlay
            m={'assets':{str(f.relative_to(source)):rec(f) for f in source.rglob('*') if f.is_file()}}
        else:
            subprocess.run([sys.executable,str(HERE/'build_lanternreach_vr_inventory_r07_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
            source=held/'overlay';m=json.loads((held/'manifest.json').read_text())
        assert rec(source/MODULE)['sha256']==R07
        dest=a.output/'overlay';shutil.copytree(source,dest)
        j=dest/MODULE;j.write_text(patch_runtime(j.read_text()));assert rec(j)['sha256']==NEW_JS
        for p in m['assets']:
            if p!=MODULE:assert rec(source/p)==rec(dest/p)
        m['assets']={k:rec(dest/k) for k in m['assets']}
        for name,expected in CONTROLLER_HASHES.items():
            p=a.controller_assets/name;assert rec(p)['sha256']==expected
            suffix=CONTROLLER_REL/name;target=dest/suffix;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);m['assets'][str(suffix)]=rec(target)
        m['qaOnly']=True
        m['vrInventoryR08']={'releaseMode':'review-only','deploymentApproved':False,'physicalHeadsetVerified':False,'priorIntegratedReview':'#617','directionalSkillBindings':True,'skillPresentation':'orbs-readable','menuHoldMs':350,'menuWhenExposed':True,'originalControllerMeshes':True,'raysOnlyWithOpenPanels':True,'slots':10,'bagRows':6,'bagCols':10}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        print('REVIEW_ONLY_R08_EXACT_ASSETS',json.dumps(m['assets']))
if __name__=='__main__':main()
