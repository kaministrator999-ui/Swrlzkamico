#!/usr/bin/env python3
"""Second reviewed UI candidate: collision-aware camera controls and ASCII zoom glyph.
Apply only to a clean, previously verified runtime; do not change any starter asset."""
import hashlib,json,os,re
from pathlib import Path
R=Path('.deploy/engine-runtime/payload')
U=Path('.deploy/engine-uv/payload')
def rec(data):return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
p=R/'manifest.json';m=json.loads(p.read_text())
assert m['qaOnly'] is False and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
assert m['assets']['swrlz-engine-v11.552.js']['sha256']=='5367c5b959c875c76fbb17bc198f929975148cbf962a7b4250e0c941915be751'
up=U/'manifest.json';u=json.loads(up.read_text())
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==m['requiredStarterAssets']
for rel,meta in u['assets'].items():
    assert rec((U/'overlay'/rel).read_bytes())=={k:meta[k] for k in ('sha256','bytes')}
up.write_text(json.dumps(u,indent=2)+'\n')
rel='swrlz-engine-v11.552.js';target=R/'overlay'/rel
data=target.read_bytes();assert rec(data)==m['assets'][rel]
s=data.decode()
# Exact prior function; its simple body uses no braces inside strings.
marker='function safeTop(){'
assert s.count(marker)==1
a=s.index(marker);start=a+len(marker)-1;depth=0
for end in range(start,len(s)):
    if s[end]=='{':depth+=1
    elif s[end]=='}':
        depth-=1
        if depth==0:break
else:raise AssertionError('unterminated safeTop')
old=s[a:end+1]
assert 'ViewportModes' in old and '[data-component-controls]' in old and 'getBoundingClientRect' in old
assert re.search(r'\bif\(!stage\)',old)
src=Path('projects/swrlz-forge-moba/runtime/model_studio_camera_v11_430.js').read_text()
new=src[src.index(' function safeTop(){'):src.index('\n function refresh(){')].strip()
s=s[:a]+new+s[end+1:]
# Bound the same widget refresh expression in the existing camera owner.
pattern=r"widget\.hidden\s*=\s*!usable\(\)\s*;\s*widget\.style\.top\s*=\s*safeTop\(\)\s*\+\s*['\"]px['\"]\s*;"
new_refresh=src[src.index('  const placement=orientationPlacement()'):src.index('\n  const output=widget.querySelector')].strip()
s,n=re.subn(pattern,lambda _:new_refresh,s);assert n==1,('camera refresh',n)
pattern=r"(state\.installedPanel\s*=\s*panel\s*;)(?=panel\.addEventListener\(['\"]click['\"])"
s,n=re.subn(pattern,lambda a:a[1]+"panel.addEventListener('toggle',()=>requestAnimationFrame(refresh),true);",s);assert n==1,('camera install',n)
# Match only the existing native zoom-in button, independent of bundler escaping.
pattern=r'(<button\s+id\s*=\s*\\?["\x27]modelAtelierZoomIn\\?["\x27][^<>]*>)([^<>]*)(</button>)'
def zoom(m):
    assert 'Zoom in' in m[1],m[1]
    return m[1]+'+'+m[3]
s,n=re.subn(pattern,zoom,s)
assert n==1,('zoom label',n,[s[max(0,m.start()-100):m.end()+140] for m in list(re.finditer('modelAtelierZoomIn',s))[:4]])
# Keep the collapsed native pose menu on one line at compact widths.
pattern=r'<summary>[^<>]{0,24}Pose & camera frames</summary>'
s,n=re.subn(pattern,lambda _: '<summary>Pose & camera</summary>',s)
assert n==1,('pose summary',n,[s[max(0,m.start()-100):m.end()+80] for m in list(re.finditer('Pose & camera frames',s))[:3]])
target.write_text(s)
m['assets'][rel]=rec(target.read_bytes())
m['priorBrowserReceipt']=m['browserReceipt'];m['qaOnly']=True
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting UI02 screenshot review']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID'])
p.write_text(json.dumps(m,indent=2)+'\n')
print('UI02_CANDIDATE',m['assets'][rel])
