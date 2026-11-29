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
# The shipped bundle is esbuild whitespace-minified and may rename locals.
# Match the exact semantic assignments, including their bound local names.
ident=r'[$A-Za-z_][$\w]*'
dock=re.compile(r'(?P<state>'+ident+r')\[(?P<key>'+ident+r')\]\.rightCollapsed\s*=\s*(?P<saved>'+ident+r')\.rightCollapsed\s*===\s*(?:true|!0)\s*(?:;|(?=\}))')
def dock_replace(m):
    state,key,saved=(m[k] for k in ('state','key','saved'))
    return f"{state}[{key}].rightCollapsed=typeof {saved}.rightCollapsed==='boolean'?{saved}.rightCollapsed:{key}==='model'&&({state}.mode==='compact'||({state}.mode==='auto'&&innerWidth<700));"
text,n=dock.subn(dock_replace,text)
assert n==1,('exact dock restore assignment count',n, [text[max(0,m.start()-90):m.end()+90] for m in list(re.finditer(r'\.rightCollapsed\s*=',text))[:12]])
# Match the two adjacent status branches with the same identifiers throughout.
vr=re.compile(r'if\s*\(\s*(?P<state>'+ident+r')\.error\s*\)\s*\{\s*(?P<status>'+ident+r')\.textContent\s*=\s*(?P=state)\.error\s*;\s*(?P=status)\.dataset\.error\s*=\s*["\x27]true["\x27]\s*;?\s*\}\s*else\s+if\s*\(\s*(?P=state)\.supported\s*===\s*(?:false|!1)\s*\)\s*\{\s*(?P=status)\.textContent\s*=\s*["\x27]Headset browser required["\x27]\s*;\s*(?P=status)\.dataset\.error\s*=\s*["\x27]false["\x27]\s*;?\s*\}')
def vr_replace(m):
    state,status=m['state'],m['status']
    return f"if({state}.supported===false&&!{state}.active&&!{state}.busy){{{status}.textContent='VR: headset required';{status}.dataset.error='false';}}else if({state}.error){{{status}.textContent={state}.error;{status}.dataset.error='true';}}"
text,n=vr.subn(vr_replace,text)
assert n==1,('exact VR status branches count',n, [text[max(0,m.start()-220):m.end()+150] for m in list(re.finditer('Headset browser required',text))[:4]])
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
