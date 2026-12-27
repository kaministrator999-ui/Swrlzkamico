#!/usr/bin/env python3
"""Source-only R04 combined inventory review on top of the exact integrated R03."""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from patch_lanternreach_vr_spatial_r04 import MODULE,R03,patch_runtime
HERE=Path(__file__).resolve().parent
NEW_JS='4de1099acae48160e627dda2c9eb3d8cbe00c913caa3b3ae5cf4cc606fdcee36'
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);p.add_argument('--prior-overlay',type=Path);a=p.parse_args()
    assert not a.output.exists()
    with tempfile.TemporaryDirectory(prefix='lanternreach-vr-inventory-r04-') as tmp:
        held=Path(tmp)/'held'
        if a.prior_overlay:
            source=a.prior_overlay
            m={'assets':{str(f.relative_to(source)):rec(f) for f in source.rglob('*') if f.is_file()}}
        else:
            subprocess.run([sys.executable,str(HERE/'build_lanternreach_vr_inventory_r03_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
            source=held/'overlay';m=json.loads((held/'manifest.json').read_text())
        assert rec(source/MODULE)['sha256']==R03
        dest=a.output/'overlay';shutil.copytree(source,dest)
        j=dest/MODULE;j.write_text(patch_runtime(j.read_text()));assert rec(j)['sha256']==NEW_JS
        for p in m['assets']:
            if p!=MODULE:assert rec(source/p)==rec(dest/p)
        m['assets']={k:rec(dest/k) for k in m['assets']};m['qaOnly']=True
        m['vrInventoryR04']={'releaseMode':'review-only','deploymentApproved':False,'physicalHeadsetVerified':False,'priorIntegratedReview':'#613','directionalSkillBindings':True,'slots':10,'bagRows':6,'bagCols':10}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        print('REVIEW_ONLY_R04_EXACT_ASSETS',json.dumps(m['assets']))
if __name__=='__main__':main()
