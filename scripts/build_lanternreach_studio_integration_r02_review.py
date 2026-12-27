#!/usr/bin/env python3
"""Source-only follow-up: VR four-panel R02 + native studio workflow R03/R04 on integrated R01."""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from build_lanternreach_studio_integration_review import MODULE,EXPECTED_JS,EXPECTED_HTML,rec
from patch_lanternreach_vr_spatial_r02 import patch_runtime as vr_r02
from patch_studio_workflow_r03 import patch_js as studio_r03
HERE=Path(__file__).resolve().parent
NEW_JS='bb150b100f6670f06421bc2d33f5e6242deb5a160772f1ff754e1af03ecfcd33'
NEW_HTML='d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96'
SOURCE_PINS={'integration_r01':'3eb6102d9b2568f98838421e9a4c6c3e9a44383f','vr_r02':'5d6f833f130bec855a425acfaf04fe6c2e7e28a6','studio_r03':'396dfead6db225679215b10c01463f95ebdaeb69','studio_r04':'28ce14d5a9ec35488f656c28300d8f6c3cd54928'}
def apply(source,output):
    assert not output.exists() and source.resolve()!=output.resolve()
    assert rec(source/MODULE)['sha256']==EXPECTED_JS
    assert rec(source/'index.html')['sha256']==rec(source/'modeler.html')['sha256']==EXPECTED_HTML
    shutil.copytree(source,output)
    j=output/MODULE;j.write_text(studio_r03(vr_r02(j.read_text())))
    assert rec(j)['sha256']==NEW_JS
    css=(HERE/'studio_workflow_r04.css').read_text()
    for n in ('index.html','modeler.html'):
        h=output/n;s=h.read_text();assert 'SE-STUDIO-WORKFLOW-R04' not in s and s.count('</head>')==1
        h.write_text(s.replace('</head>', '<style id="seStudioWorkflowR04">\n'+css+'\n</style>\n</head>',1))
        assert rec(h)['sha256']==NEW_HTML
    for f in source.rglob('*'):
        if f.is_file() and f.name not in (MODULE,'index.html','modeler.html'):assert rec(f)==rec(output/f.relative_to(source))
    print(json.dumps({k:rec(output/k) for k in (MODULE,'index.html','modeler.html')},indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload');p.add_argument('--output',required=True,type=Path);p.add_argument('--prior-overlay',type=Path,help='Apply to exact verified integrated R01 overlay (no manifest).');a=p.parse_args()
    if a.output.exists():raise ValueError('Output must be new private review directory')
    if a.prior_overlay:apply(a.prior_overlay.resolve(),a.output.resolve());return
    with tempfile.TemporaryDirectory(prefix='lanternreach-integration-r02-review-') as tmp:
        held=Path(tmp)/'held';subprocess.run([sys.executable,str(HERE/'build_lanternreach_studio_integration_review.py'),'--source',str(a.source.resolve()),'--output',str(held)],check=True)
        apply(held/'overlay',a.output/'overlay');m=json.loads((held/'manifest.json').read_text());m['assets']={k:rec(a.output/'overlay'/k) for k in m['assets']};m['qaOnly']=True;m['integratedReviewR02']={'sourcePins':SOURCE_PINS,'releaseMode':'review-only','physicalHeadsetVerified':False,'deploymentApproved':False}
        (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':main()
