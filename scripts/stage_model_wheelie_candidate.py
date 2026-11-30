#!/usr/bin/env python3
"""Prepare a QA-only §E wheelie overlay in a separate directory. Never publishes."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'.deploy/engine-runtime/payload'
WHEEL=ROOT/'projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js'
def record(data):
    return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True,help='New isolated QA payload directory')
    args=ap.parse_args()
    out=args.out.resolve()
    if out.exists() or out.is_relative_to(ROOT/'.deploy'):
        raise SystemExit('Use a new directory outside the tracked deployment payloads')
    script=WHEEL.read_text(encoding='utf-8')
    if '</script' in script.lower():
        raise SystemExit('Unsafe inline script terminator')
    subprocess.run(['node','--check',str(WHEEL)],check=True)
    manifest=json.loads((SOURCE/'manifest.json').read_text())
    for name, expected in manifest['assets'].items():
        if record((SOURCE/'overlay'/name).read_bytes()) != expected:
            raise SystemExit('Source integrity mismatch: '+name)
    shutil.copytree(SOURCE,out)
    for page in ('index.html','modeler.html'):
        target=out/'overlay'/page
        html=target.read_bytes()
        marker=b'<script id="seModelWheelieCandidate">'
        if html.count(b'</body>')!=1 or marker in html:
            raise SystemExit('Unexpected HTML insertion point: '+page)
        changed=html.replace(b'</body>',marker+script.encode('utf-8')+b'</script>\n</body>',1)
        target.write_bytes(changed)
        manifest['assets'][page]=record(changed)
    manifest['priorBrowserReceipt']=manifest.get('browserReceipt')
    manifest['qaOnly']=True
    manifest['browserReceipt']={'realStarterCard':False,'errors':['Modeling wheelie awaits desktop/mobile Chromium QA']}
    manifest['modelWheelieCandidate']={'source':str(WHEEL.relative_to(ROOT)),**record(WHEEL.read_bytes()),'sourceCommit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'qaOnly':True,'out':str(out),'wheel':manifest['modelWheelieCandidate'],'pages':{p:manifest['assets'][p] for p in ('index.html','modeler.html')}},indent=2))
if __name__=='__main__':main()
