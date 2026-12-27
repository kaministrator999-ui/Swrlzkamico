#!/usr/bin/env python3
"""Source-only R09 enlarged inventory review on top of exact integrated R08."""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from patch_lanternreach_vr_spatial_r09 import MODULE,R08,patch_runtime
HERE=Path(__file__).resolve().parent
NEW_JS='7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482'
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);p.add_argument('--prior-overlay',type=Path);a=p.parse_args()
    assert not a.output.exists()
    with tempfile.TemporaryDirectory(prefix='lanternreach-vr-inventory-r09-') as tmp:
        held=Path(tmp)/'held'
        if a.prior_overlay:
            source=a.prior_overlay
            m={'assets':{str(f.relative_to(source)):rec(f) for f in source.rglob('*') if f.is_file()}}
        else:
            subprocess.run([sys.executable,str(HERE/'build_lanternreach_vr_inventory_r08_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
            source=held/'overlay';m=json.loads((held/'manifest.json').read_text())
        assert len(m['assets'])==8
        assert rec(source/MODULE)['sha256']==R08
        dest=a.output/'overlay';shutil.copytree(source,dest)
        j=dest/MODULE;j.write_text(patch_runtime(j.read_text()));assert rec(j)['sha256']==NEW_JS
        for p in m['assets']:
            if p!=MODULE:assert rec(source/p)==rec(dest/p)
        m['assets']={k:rec(dest/k) for k in m['assets']};m['qaOnly']=True
        m['vrInventoryR09']={'releaseMode':'review-only','deploymentApproved':False,'physicalHeadsetVerified':False,'priorIntegratedReview':'#618','panelScale':1.18,'bubbleScale':1.14,'hintScale':1.14,'centerGapWorld':.20,'inventoryDepth':2.16,'slots':10,'bagRows':6,'bagCols':10}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        print('REVIEW_ONLY_R09_EXACT_ASSETS',json.dumps(m['assets']))
if __name__=='__main__':main()
