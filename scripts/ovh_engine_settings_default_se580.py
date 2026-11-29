#!/usr/bin/env python3
"""SE580: start Model Studio with top settings collapsed on fresh sessions.
Preserve explicit localStorage choice; change no other model or editor behavior."""
import hashlib,json,os,re
from pathlib import Path
R=Path('.deploy/engine-runtime/payload')
U=Path('.deploy/engine-uv/payload')
SRC=Path('projects/swrlz-forge-moba/runtime/engine_wisp_boot_atelier_v11_185.js')
def rec(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
p=R/'manifest.json';m=json.loads(p.read_text())
assert m['qaOnly'] is False and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
up=U/'manifest.json';u=json.loads(up.read_text())
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==m['requiredStarterAssets']
for rel,r in u['assets'].items():
    assert rec((U/'overlay'/rel).read_bytes())=={k:r[k] for k in ('sha256','bytes')}
up.write_text(json.dumps(u,indent=2)+'\n')
rel='swrlz-engine-v11.552.js';target=R/'overlay'/rel
data=target.read_bytes();assert rec(data)==m['assets'][rel]
pattern=r"(\bconst\s+defaultOpen\s*=\s*)!window\.matchMedia\(\s*['\"]\(max-width:700px\), \(pointer:coarse\)['\"]\s*\)\.matches\s*;"
def patch(s):
    result,n=re.subn(pattern,lambda match:match.group(1)+'false;',s)
    assert n==1,('exact settings default anchor',n)
    assert 'swrlz-atelier-top-settings-open-v1' in result
    return result
SRC.write_text(patch(SRC.read_text()))
target.write_text(patch(data.decode()))
m['assets'][rel]=rec(target.read_bytes())
m['priorBrowserReceipt']=m['browserReceipt'];m['qaOnly']=True
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native screenshot review']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID'])
p.write_text(json.dumps(m,indent=2)+'\n')
print('SE580_DEFAULT_COLLAPSED',m['assets'][rel])
