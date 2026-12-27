#!/usr/bin/env python3
"""Pinned source-only combination: held #603 + flat R07 + VR R01 + Studio R02b + Startup R01."""
import argparse, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from patch_lanternreach_hero_inventory_r07 import patch_js as flat_js, patch_html as flat_html,BASE_JS,BASE_HTML
from patch_lanternreach_vr_spatial_r01 import patch_runtime as vr_js
from patch_studio_shell_r01 import patch_js as studio_1_js,patch_html as studio_1_html
from patch_studio_shell_r02 import patch_js as studio_2_js,patch_html as studio_2_html
from patch_startup_templates_r01 import patch_html as startup_html
HERE=Path(__file__).resolve().parent
MODULE='swrlz-engine-v11.552.js';EXPECTED_JS='ee84b5c1eb0242de9ef56f7c3ccc7da505417753fa88748b7cfcae97697f8f61';EXPECTED_HTML='ce47e77f083f376e4f94d608cbc9a7f9a8c941a968e2a0f2f4a94c99c546bb93'
PINS={'r05':'6b386d025e541364f89ad709cb83d7fce51592fd','flat_r07':'d3d16160d1ee065584191b5296cdca166570d721','vr_r01':'617287b46fc323b6757faa3163f3d89d9212d2be','studio_r02b':'681e1b61bb4b879d06042cb7d6b8701355cf006a','startup_r01':'e35020bf1bf9f1afef36f8bbf3be2a67a13d2f10'}
def rec(p):
    data=p.read_bytes();return dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
def apply(source,output):
    assert not output.exists() and source.resolve()!=output.resolve()
    assert rec(source/MODULE)['sha256']==BASE_JS
    assert rec(source/'index.html')['sha256']==rec(source/'modeler.html')['sha256']==BASE_HTML
    shutil.copytree(source,output)
    j=output/MODULE;j.write_text(studio_2_js(studio_1_js(vr_js(flat_js(j.read_text())))))
    for name in ('index.html','modeler.html'):
        h=output/name;h.write_text(startup_html(studio_2_html(studio_1_html(flat_html(h.read_text())))))
    assert rec(j)['sha256']==EXPECTED_JS
    assert rec(output/'index.html')['sha256']==rec(output/'modeler.html')['sha256']==EXPECTED_HTML
    for f in source.rglob('*'):
        if f.is_file() and f.name not in (MODULE,'index.html','modeler.html'):assert rec(f)==rec(output/f.relative_to(source))
    print(json.dumps({k:rec(output/k) for k in (MODULE,'index.html','modeler.html')},indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',required=True,type=Path);p.add_argument('--held-overlay',type=Path,help='Rebuild from already verified #603 overlay (no manifest).');a=p.parse_args()
    if a.output.exists():raise ValueError('Output must be new private review directory')
    if a.held_overlay:apply(a.held_overlay.resolve(),a.output.resolve());return
    with tempfile.TemporaryDirectory(prefix='lanternreach-integration-review-') as tmp:
        held=Path(tmp)/'held';subprocess.run([sys.executable,str(HERE/'build_emberfall_equipment_panels_b14_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
        apply(held/'overlay',a.output/'overlay');m=json.loads((held/'manifest.json').read_text());m['assets']={k:rec(a.output/'overlay'/k) for k in m['assets']};m['qaOnly']=True;m['integratedReview']={'sourcePins':PINS,'releaseMode':'review-only','physicalHeadsetVerified':False,'deploymentApproved':False}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':main()
