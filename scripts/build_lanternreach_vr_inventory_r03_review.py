#!/usr/bin/env python3
"""Source-only R03 combined inventory review on top of the exact integrated R02."""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from patch_lanternreach_vr_spatial_r03 import MODULE,R02,patch_runtime
HERE=Path(__file__).resolve().parent
NEW_JS='684d7338ae65549f2bb46de9eeac0957e8c244ed6a976371a3b851322ddc618b'
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);p.add_argument('--prior-overlay',type=Path);a=p.parse_args()
    assert not a.output.exists()
    with tempfile.TemporaryDirectory(prefix='lanternreach-vr-inventory-r03-') as tmp:
        held=Path(tmp)/'held'
        if a.prior_overlay:
            source=a.prior_overlay
            m={'assets':{str(f.relative_to(source)):rec(f) for f in source.rglob('*') if f.is_file()}}
        else:
            subprocess.run([sys.executable,str(HERE/'build_lanternreach_studio_integration_r02_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
            source=held/'overlay';m=json.loads((held/'manifest.json').read_text())
        assert rec(source/MODULE)['sha256']==R02
        dest=a.output/'overlay';shutil.copytree(source,dest)
        j=dest/MODULE;j.write_text(patch_runtime(j.read_text()));assert rec(j)['sha256']==NEW_JS
        for p in m['assets']:
            if p!=MODULE:assert rec(source/p)==rec(dest/p)
        m['assets']={k:rec(dest/k) for k in m['assets']};m['qaOnly']=True
        m['vrInventoryR03']={'releaseMode':'review-only','deploymentApproved':False,'physicalHeadsetVerified':False,'priorIntegratedReview':'#612','slots':10,'bagRows':6,'bagCols':10}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
        print('REVIEW_ONLY_R03_EXACT_ASSETS',json.dumps(m['assets']))
if __name__=='__main__':main()
