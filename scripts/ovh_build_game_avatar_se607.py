#!/usr/bin/env python3
"""Integrate a native game avatar without modifying Synthia's released model asset."""
import hashlib,json,os,importlib.util
from pathlib import Path
T=Path('.deploy/engine-runtime/payload');R=Path('.deploy/engine-uv/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def integrate(s):
 def patch(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b,1)
 start=s.index('function se604SolveArm(side,t){');end=s.index('function se604ApplyOverlay',start)
 solver=s[start:end].replace('function se604SolveArm(side,t){','function se607SolveArm(bones,side,t){').replace('se220Bones','bones')
 s=s[:start]+'function se604SolveArm(side,t){return se607SolveArm(se220Bones,side,t)}\n'+solver+s[end:]
 a=s.index(' // No baked head, shoulder, elbow, wrist or finger motion in embodied mode.')
 b=s.index('function se605ApplyAuthority',a)
 mask=s[a:b].replace('s.rig.bones','rig.bones')
 s=s[:a]+' return se607MaskPose(s.rig,pose);\n}\nfunction se607MaskPose(rig,pose){\n'+mask+s[b:]
 patch('create:se605CreateAuthority,enter:requestCamera=>','create:se605CreateAuthority,solveArm:se607SolveArm,maskPose:se607MaskPose,enter:requestCamera=>')
 patch('const SE280_SPELLS=Object.freeze(',Path('scripts/ovh_synthia_game_avatar_se607.js').read_text()+'\nconst SE280_SPELLS=Object.freeze(')
 patch('function clearAll(){if(playing||simulating)','function clearAll(){if(se607Game)se607Cleanup();if(playing||simulating)')
 patch('function se181XRRelease(){se279Cleanup();','function se181XRRelease(){if(se607Game)se607LeaveSession();se279Cleanup();')
 patch('if(renderer.xr.isPresenting){se191XRRenderFrame();se181XRRender();se192VRFrame();se193XRFrame();renderer.render(scene,camera);','if(!renderer.xr.isPresenting)se607DesktopFrame(dt);if(renderer.xr.isPresenting){se191XRRenderFrame();se181XRRender();if(!se607XRFrame(se340Frame,dt)){se192VRFrame();se193XRFrame()}renderer.render(scene,camera);')
 return s
def main():
 mp=T/'manifest.json';m=json.loads(mp.read_text());up=R/'manifest.json';u=json.loads(up.read_text())
 assert not m['qaOnly'] and m['browserReceipt']['realStarterCard'] and m['assets']['swrlz-engine-v11.552.js']['sha256']=='dfa53e70aca18e72d34e8f284de68736b381d50c75e3ac6dddee7c3ec271ba80'
 # Accept only the exact released base or the byte-identical approved game chrome.
 approved_html='f8e2f488aa8c2911cdc0cbad8cb35af80b5a9b78e537117023535bca924993c6'
 assert m['assets']['modeler.html']['sha256'] in ('a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76',approved_html)
 spec=importlib.util.spec_from_file_location('game_chrome',Path('projects/swrlz-forge-moba/patches/ovh_ui26_game_chrome.py'))
 chrome=importlib.util.module_from_spec(spec);spec.loader.exec_module(chrome)
 approved_pages={}
 for page in ('index.html','modeler.html'):
  raw=(T/'overlay'/page).read_bytes();assert sha(raw)==m['assets'][page]['sha256'] and len(raw)==m['assets'][page]['bytes']
  patched=chrome.apply(raw.decode()).encode();assert sha(patched)==approved_html
  assert chrome.apply(patched.decode()).encode()==patched
  approved_pages[page]=patched
 assert approved_pages['index.html']==approved_pages['modeler.html']
 assert m['requiredStarterAssets'][S]['sha256']=='7ab6e4cc63cc54c284ea6df1e59ee6f60ee1a65103be5bd8f53836496f885e74'
 for rel,rec in m['requiredStarterAssets'].items():
  b=(R/'overlay'/rel).read_bytes();assert sha(b)==rec['sha256'] and len(b)==rec['bytes']
 path=T/'overlay/swrlz-engine-v11.552.js';data=path.read_bytes();assert sha(data)==m['assets']['swrlz-engine-v11.552.js']['sha256']
 clean=integrate(data.decode()).encode()
 out=Path('game-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 # Package the approved entry pages with the game runtime. Candidate/release
 # stages must consume and verify these exact files, not resurrect old HTML.
 for page,data in approved_pages.items():(out/page).write_bytes(data)
 # Only source-level integration here. Server candidate staging is a separate
 # operation, so a failed game build cannot overwrite the released model.
 (out/'build.json').write_text(json.dumps(dict(clean=dict(sha256=sha(clean),bytes=len(clean)),scene=m['requiredStarterAssets'][S],assetChanged=False,requiredEntryPages={page:dict(sha256=sha(data),bytes=len(data)) for page,data in approved_pages.items()},gameChromeReviewRun=46330220201),indent=2))
 print('SE607_GAME_BUILD',sha(clean))
if __name__=='__main__':main()
