#!/usr/bin/env python3
"""Isolated source-only civic + B13 composition; no staging or deploy.
Pass exact reviewed animated-menu candidate manifest and authoritative JS/HTML hashes.
"""
import argparse,hashlib,json,subprocess,sys,shutil
from pathlib import Path
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
HERE=Path(__file__).resolve().parent
def rec(p):
 data=p.read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--expected-js',required=True);p.add_argument('--expected-html',required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 assert src!=out and not out.exists() and src not in out.parents
 manifest=json.loads((src/'manifest.json').read_text());assets=manifest['assets'];overlay=src/'overlay'
 assert manifest.get('emberfallAnimatedMenu') and 'lanternreachCivic' not in manifest and 'lanternreachBridge' not in manifest
 assert set(assets)==FIXED and all(rec(overlay/k)==v for k,v in assets.items())
 assert assets[MODULE]['sha256']==a.expected_js and assets['modeler.html']['sha256']==a.expected_html and assets['index.html']==assets['modeler.html']
 out.mkdir()
 civic=out/'civic-intermediate';combined=out/'overlay'
 def run(*args):subprocess.run(args,check=True)
 run(sys.executable,str(HERE/'patch_lanternreach_civic_replay.py'),str(overlay),str(civic))
 run(sys.executable,str(HERE/'patch_lanternreach_bridge_civic_menu.py'),str(civic),str(combined))
 run('node',str(HERE/'test_lanternreach_combined_civic.cjs'),str(combined),str(overlay))
 run('node',str(HERE/'test_lanternreach_combined_bridge.cjs'),str(civic),str(combined))
 run('node',str(HERE/'test_lanternreach_combined_menu.cjs'),str(overlay),str(civic),str(combined))
 result={k:rec(combined/k) for k in FIXED}
 assert result['index.html']==result['modeler.html'] and all(result[k]==assets[k] for k in FIXED if k.startswith('assets/'))
 shutil.rmtree(civic)
 receipt={'qaOnly':True,'scope':'Source composition diagnostic; browser, actual Drive assets, release gating and deployment not verified','baseline':assets,'assets':result,'staticAndVMTestsPassed':True}
 (out/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()

