#!/usr/bin/env python3
"""SE581 combined UI candidate: SE580 settings default + compact docks and tabs.
Requires a clean, current production payload. Never apply atop qaOnly or change
starter assets. Source files on the review branch are the intended changes.
"""
import hashlib,json,os,re
from pathlib import Path
R=Path('.deploy/engine-runtime/payload')
U=Path('.deploy/engine-uv/payload')
SOURCE=Path('projects/swrlz-forge-moba/runtime')
def record(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def once(s,old,new):
    assert s.count(old)==1,('source anchor drift',old)
    return s.replace(old,new,1)
p=R/'manifest.json';m=json.loads(p.read_text())
assert m['qaOnly'] is False and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
u_path=U/'manifest.json';u=json.loads(u_path.read_text())
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==m['requiredStarterAssets']
for rel,r in u['assets'].items():
    assert record((U/'overlay'/rel).read_bytes())=={k:r[k] for k in ('sha256','bytes')}
u_path.write_text(json.dumps(u,indent=2)+'\n')
rel='swrlz-engine-v11.552.js';target=R/'overlay'/rel
raw=target.read_bytes();assert record(raw)==m['assets'][rel]
text=raw.decode()
pattern=r"(\bconst\s+defaultOpen\s*=\s*)!window\.matchMedia\(\s*['\"]\(max-width:700px\), \(pointer:coarse\)['\"]\s*\)\.matches\s*;"
if re.search(pattern,text):
    text,n=re.subn(pattern,lambda match:match.group(1)+'false;',text)
    assert n==1
else:
    assert text.count('swrlz-atelier-top-settings-open-v1')==1
    assert re.search(r'\bconst\s+defaultOpen\s*=\s*false;',text)
old='state[k].rightCollapsed=r.rightCollapsed===true;'
new="state[k].rightCollapsed=typeof r.rightCollapsed==='boolean'?r.rightCollapsed:k==='model'&&(state.mode==='compact'||(state.mode==='auto'&&innerWidth<700));"
text=once(text,old,new)
# Preserve actual VR errors while distinguishing unsupported hardware.
old_vr="  if(state.error){status.textContent=state.error;status.dataset.error='true';}\n  else if(state.supported===false){status.textContent='Headset browser required';status.dataset.error='false';}"
new_vr="  // Missing immersive support is a capability notice, not a model error.\n  if(state.supported===false&&!state.active&&!state.busy){status.textContent='VR: headset required';status.dataset.error='false';}\n  else if(state.error){status.textContent=state.error;status.dataset.error='true';}"
text=once(text,old_vr,new_vr)
target.write_text(text)
m['assets'][rel]=record(target.read_bytes())
css=(SOURCE/'studio_editor_layout_v11_320.css').read_text()
marker='/* SE581_COMPACT_NAVIGATION:'
assert css.count(marker)==1
extra=css[css.index(marker):]
for rel in ('modeler.html','index.html'):
    target=R/'overlay'/rel
    raw=target.read_bytes();assert record(raw)==m['assets'][rel]
    text=raw.decode();assert marker not in text
    text=once(text,'</head>','<style id="se581CompactNavigation">\n'+extra+'\n</style>\n</head>')
    target.write_text(text);m['assets'][rel]=record(target.read_bytes())
m['priorBrowserReceipt']=m['browserReceipt'];m['qaOnly']=True
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting SE581/SE582 UI mobile and desktop review']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID'])
p.write_text(json.dumps(m,indent=2)+'\n')
print('SE581_CANDIDATE',json.dumps(m['assets']))
