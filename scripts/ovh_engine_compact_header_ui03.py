#!/usr/bin/env python3
"""UI03 isolated header candidate. Never change model data or renderer JS."""
import hashlib,json,os
from pathlib import Path
R=Path('.deploy/engine-runtime/payload')
U=Path('.deploy/engine-uv/payload')
def rec(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
p=R/'manifest.json';m=json.loads(p.read_text())
assert m['qaOnly'] is False and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
assert m['assets']['swrlz-engine-v11.552.js']['sha256']=='af10be6ae6c17133d132641c6a810885d9b574e5ac5c937be0922f52c8a45467'
up=U/'manifest.json';u=json.loads(up.read_text())
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==m['requiredStarterAssets']
for rel,meta in u['assets'].items():
    assert rec((U/'overlay'/rel).read_bytes())=={k:meta[k] for k in ('sha256','bytes')}
up.write_text(json.dumps(u,indent=2)+'\n')
src=Path('projects/swrlz-forge-moba/runtime/studio_editor_layout_v11_320.css').read_text()
marker='/* UI03_HEADER_COMPACTION'
assert src.count(marker)==1
css=src[src.index(marker):]
for rel in ('index.html','modeler.html'):
    target=R/'overlay'/rel
    raw=target.read_bytes();assert rec(raw)==m['assets'][rel]
    text=raw.decode()
    assert marker not in text and text.count('</head>')==1
    target.write_text(text.replace('</head>','<style id="ui03CompactHeader">\n'+css+'\n</style>\n</head>',1))
    m['assets'][rel]=rec(target.read_bytes())
m['priorBrowserReceipt']=m['browserReceipt'];m['qaOnly']=True
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting UI03 header screenshot review']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID'])
p.write_text(json.dumps(m,indent=2)+'\n')
print('UI03_HEADER_CANDIDATE',json.dumps(m['assets']))
