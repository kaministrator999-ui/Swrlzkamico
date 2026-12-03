#!/usr/bin/env python3
"""Build the §E environment viewport candidate, never modifying or deploying the sealed source."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.deploy/engine-runtime/payload'
REL='swrlz-engine-v11.552.js'
def rec(raw): return {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def build(dest):
    m=json.loads((R/'manifest.json').read_text())
    assert not m['qaOnly'], 'Expected sealed source'
    for rel,meta in m['assets'].items():
        assert rec((R/'overlay'/rel).read_bytes())==meta,rel
    patches=json.loads((ROOT/'scripts/environment_viewport_replacements.json').read_text())
    for rel,meta in m['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        if rel==REL:
            text=raw.decode('utf-8')
            for anchor,replacement in patches:
                if text.count(anchor)!=1: raise ValueError('Unexpected anchor: '+anchor[:120])
                text=text.replace(anchor,replacement,1)
            raw=text.encode('utf-8')
        f=dest/'overlay'/rel
        f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
        m['assets'][rel]=rec(raw)
    m['priorBrowserReceipt']=m['browserReceipt']
    m['qaOnly']=True
    m['browserReceipt']={'realStarterCard':False,'errors':['Environment viewport native browser review pending']}
    m['environmentViewport']={'scope':'editor only; scale, fog, zoom, clipping, grid, lighting','visualApproval':False}
    m.pop('capturePlan',None)
    (dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    # Bundle is ESM; compile without executing DOM code.
    tmp=dest/'viewport-syntax.mjs'
    tmp.write_bytes((dest/'overlay'/REL).read_bytes())
    try: subprocess.run(['node','--check',str(tmp)],check=True)
    finally: tmp.unlink(missing_ok=True)
    print('ENVIRONMENT_VIEWPORT_CANDIDATE_BUILT',m['assets'][REL]['sha256'])
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Usage: ovh_environment_viewport_candidate.py OUTPUT_DIRECTORY')
    dest=Path(sys.argv[1]).resolve()
    if dest==R.resolve() or dest.is_relative_to(R.resolve()): raise SystemExit('Use isolated output')
    dest.mkdir(parents=True,exist_ok=True)
    build(dest)
