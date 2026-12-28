#!/usr/bin/env python3
"""R15: visible native VR entry on standalone game HUD; no gameplay changes."""
import pathlib,shutil,sys,hashlib
src,out=map(pathlib.Path,sys.argv[1:3]);assert not out.exists() and not out.resolve().is_relative_to(src.resolve())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src/'swrlz-engine-v11.552.js')=='7ba4cb199926a9ce6e2982dc1e88d1484b6112179474f085d7ab11530057c48f'
assert sha(src/'index.html')==sha(src/'modeler.html')=='4cbb6caebd06e53fd70c885711411d28d576d7ae370e426376e0bf2e3e326382'
shutil.copytree(src,out)
p=out/'swrlz-engine-v11.552.js';s=p.read_text();a="  document.body.classList.add('ef628-game-session');window.dispatchEvent(new Event('resize'));ef194RefreshHud(true);";assert s.count(a)==1
add='''  // R15: standalone game presentation hides the editor toolbar. Preserve the
  // trusted native WebXR entry with a visible, fresh user-gesture control.
  let vr=q('ef628EnterGameVR');
  if(!vr){
   vr=document.createElement('button');vr.id='ef628EnterGameVR';vr.type='button';vr.textContent='Enter VR';vr.setAttribute('aria-label','Enter the current game in immersive VR');hud.append(vr);
   vr.onclick=async()=>{if(!document.body.classList.contains('ef628-game-session')||!ef194.session||se181XR.busy||se181XR.session)return;vr.disabled=true;vr.textContent='Opening…';try{const ok=await se181XREnter();if(ok&&se181XR.session){vr.hidden=true;se181XR.session.addEventListener('end',()=>{vr.hidden=!navigator.xr;vr.disabled=false;vr.textContent='Enter VR'},{once:true});}else{toast('Could not enter VR: '+(se181XR.lastError||'Immersive WebXR unavailable'));}}finally{vr.disabled=false;vr.textContent='Enter VR';}};
  }
  vr.hidden=!navigator.xr||!!se181XR.session;vr.disabled=false;
  if(navigator.xr&&!se181XR.capabilityChecked)void se181XRCheckSupport().then(ok=>{if(!ok)vr.hidden=true});
  else if(se181XR.capabilityChecked&&!se181XR.supported)vr.hidden=true;
'''
p.write_text(s.replace(a,add+a))
h=out/'index.html';t=h.read_text();marker='#ef628ReturnMenu{display:none}';assert t.count(marker)==1
css='''#ef628EnterGameVR{display:none}
html body.ef628-game-session #ef194Hud #ef628EnterGameVR:not([hidden]){display:block;position:absolute;top:66px;right:10px;z-index:7;min-width:86px;min-height:48px;border:1px solid #68b8c2;border-radius:12px;background:#19343cea;color:#d0fbff;font:750 14px/1.15 system-ui,sans-serif;pointer-events:auto;touch-action:manipulation;padding:7px 12px}
html body.ef628-game-session #ef194Hud #ef628EnterGameVR:focus-visible{outline:3px solid #7adae5;outline-offset:2px}
'''
t=t.replace(marker,css+marker);h.write_text(t);(out/'modeler.html').write_text(t)
print('R15',sha(p),sha(h))
