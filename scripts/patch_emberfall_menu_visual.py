"""Add original animated title scene and isolated live native hero selection."""
from pathlib import Path
import sys,shutil,hashlib
SRC,OUT=map(Path,sys.argv[1:3]);MODULE='swrlz-engine-v11.552.js'
def once(s,old,new):
    if s.count(old)!=1:raise ValueError(f'Expected exactly one anchor ({s.count(old)}): {old[:120]!r}')
    return s.replace(old,new,1)
if SRC.resolve()==OUT.resolve() or OUT.exists():raise ValueError('New output required')
shutil.copytree(SRC,OUT)
STYLE=r"""<style id="ef630MenuVisualStyle">
#ef630MainScene{position:fixed;inset:0;z-index:0;overflow:hidden;pointer-events:none;background:radial-gradient(ellipse at 50% 35%,#2e3555,#101621 76%)}
#ef630MainScene[hidden],#ef630HeroPreview[hidden]{display:none!important}
.ef630-scene-canvas{display:block!important;position:absolute!important;inset:0!important;width:100%!important;height:100%!important;pointer-events:none}
#ef628GameMenu[data-ef630-screen=main] .ef628-frame{z-index:1;border-color:#a7804d66;background:transparent;box-shadow:inset 0 0 55px #050b1b44}
#ef628GameMenu[data-ef630-screen=main] .ef628-frame:before{content:"";position:absolute;inset:0;border-radius:18px;background:linear-gradient(90deg,#071222e8 0,#0b14256c 43%,#0a12201a 72%),linear-gradient(0deg,#101220d9,transparent 26%);pointer-events:none;z-index:-1}
#ef628GameMenu[data-ef630-screen=main] .ef628-front{width:min(100%,510px);align-items:flex-start;text-align:left;justify-content:center;gap:13px;padding:30px 0 65px 8px}
#ef628GameMenu[data-ef630-screen=main] .ef628-seal{width:85px;filter:drop-shadow(0 0 24px #efc17385)}
#ef628GameMenu[data-ef630-screen=main] h1{font-size:clamp(34px,5vw,63px);letter-spacing:clamp(2px,.45vw,5px);white-space:nowrap;text-shadow:0 3px 22px #0a101e,0 0 32px #edb9703b}
#ef628GameMenu[data-ef630-screen=main] .ef628-front p{color:#f3e8d4;text-shadow:0 2px 5px #07101d;max-width:300px}
#ef628GameMenu[data-ef630-screen=main] #ef628SinglePlayer{background:transparent!important;border:0!important;box-shadow:none!important;padding:0!important;position:relative;overflow:visible}
#ef628GameMenu[data-ef630-screen=main] #ef628SinglePlayer .ef630-floating-face{display:flex;align-items:center;justify-content:center;width:100%;min-height:56px;border-radius:9px;background:linear-gradient(145deg,#1d2c42c9,#4a372bbf);border:1px solid #e2b872;color:#ffe8bd;box-shadow:0 6px 25px #0b1029c4,inset 0 0 18px #d6bd8455;animation:ef630Bob 4s ease-in-out infinite;backdrop-filter:blur(5px);pointer-events:none}
#ef628GameMenu[data-ef630-screen=main] #ef628SinglePlayer:hover .ef630-floating-face{background:linear-gradient(145deg,#3c4560,#745032);color:#fff3d8}
#ef628GameMenu[data-ef630-screen=main] #ef628SinglePlayer:focus-visible .ef630-floating-face{animation:none}
@keyframes ef630Bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
html #ef628GameMenu .ef628-frame{width:min(100%,1190px)}
#ef628GameMenu[data-ef630-screen=select] .ef628-split{grid-template-columns:minmax(185px,1fr) minmax(240px,1.38fr) minmax(210px,1fr);align-items:start}
#ef628GameMenu[data-ef630-screen=select] .ef628-split:has(#ef628Creation[hidden]){grid-template-columns:minmax(220px,1fr) minmax(300px,1.8fr)}
#ef630HeroPreview{min-width:0;min-height:440px;position:relative;overflow:hidden;border:1px solid #b38c54;border-radius:13px;background:radial-gradient(ellipse at 50% 36%,#353049,#101b2c);display:flex;flex-direction:column;box-shadow:inset 0 0 26px #090e1c99}
#ef630HeroScene{position:absolute;inset:0;min-width:0;min-height:0;overflow:hidden;pointer-events:none}
#ef630HeroPreview .ef630-stage-top{position:relative;z-index:1;padding:12px 13px;background:linear-gradient(#101421d9,#10142100);pointer-events:none;min-height:63px}
#ef630HeroLabel{font:700 18px/1.2 Georgia,serif;color:#f3d6a7;display:block;text-shadow:0 2px 6px #080d18}
#ef630HeroPreview .ef630-stage-eyebrow{font-size:10px;font-weight:700;color:#e8c990;letter-spacing:1.6px;text-transform:uppercase}
#ef630HeroPreview .ef630-stage-bottom{position:relative;z-index:1;margin-top:auto;padding:10px;display:flex;flex-direction:column;gap:8px;background:linear-gradient(0deg,#0b1224e8,#0b12246f,transparent);pointer-events:none}
#ef630PreviewStatus{font-size:11px;line-height:1.3;color:#eee4cb;margin-top:4px!important;text-shadow:0 1px 4px #080e1a;min-height:14px}
#ef630PreviewStatus[data-error=true]{color:#ffd0b5}
#ef630HeroPreview .ef630-rotate{display:flex;align-items:center;justify-content:space-between;gap:8px;pointer-events:none}
#ef630HeroPreview .ef630-rotate button,#ef630PreviewConnect{pointer-events:auto;border:1px solid #c8ac7b!important;background:#182238b8!important;color:#ffe5b1!important;min-width:44px;min-height:44px}
#ef630HeroPreview .ef630-rotate small{color:#e7d5b6;font-size:10px;text-shadow:0 2px 5px #080e1a}
#ef630CurrentSelection{font-size:12px;color:#ead3a4;max-width:230px;overflow-wrap:anywhere}
#ef628GameMenu[data-ef630-screen=select] #ef628StartGame{box-shadow:0 6px 20px #c08b4355}
#ef628GameMenu[data-ef630-screen=select] .ef628-bottom{position:sticky;bottom:0;z-index:3;background:#101722eb;border-top:1px solid #92704666;padding:10px 0;border-radius:4px}
@media(max-width:940px){
 #ef628GameMenu[data-ef630-screen=select] .ef628-split{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
 #ef628GameMenu[data-ef630-screen=select] .ef628-split:has(#ef628Creation[hidden]){grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
 #ef630HeroPreview{grid-column:1/-1;grid-row:1;min-height:350px}
}
@media(max-width:700px){
 #ef628GameMenu[data-ef630-screen=main] .ef628-frame:before{background:linear-gradient(0deg,#08101fe8 0,#08101fdd 32%,#101a2a24 66%,#0a13253d 100%)}
 #ef628GameMenu[data-ef630-screen=main] .ef628-front{width:100%;align-items:center;text-align:center;justify-content:flex-end;padding:18px 0 60px;gap:11px}
 #ef628GameMenu[data-ef630-screen=main] .ef628-seal{width:62px}
 #ef628GameMenu[data-ef630-screen=main] h1{font-size:clamp(32px,8vw,58px)}
 #ef628GameMenu[data-ef630-screen=select] .ef628-split,#ef628GameMenu[data-ef630-screen=select] .ef628-split:has(#ef628Creation[hidden]){grid-template-columns:minmax(0,1fr)}
 #ef630HeroPreview{grid-column:1;grid-row:1;min-height:325px;max-height:46dvh}
 #ef628GameMenu[data-ef630-screen=select] #ef628Creation{grid-row:2}
 #ef628GameMenu[data-ef630-screen=select] .ef628-split>section:first-child{grid-row:3}
 #ef628GameMenu[data-ef630-screen=select] .ef628-split:has(#ef628Creation[hidden])>section:first-child{grid-row:2}
 #ef628GameMenu[data-ef630-screen=select] .ef628-bottom{position:static;grid-template-columns:minmax(0,1fr);gap:6px}
 #ef628GameMenu[data-ef630-screen=select] #ef630CurrentSelection{max-width:none}
 #ef628GameMenu[data-ef630-screen=select] .ef628-bottom label{min-height:28px}
}
@media(prefers-reduced-motion:reduce){#ef628GameMenu #ef628SinglePlayer .ef630-floating-face{animation:none!important}}
</style>"""
MAIN='<div id="ef630MainScene" aria-hidden="true"></div>'
HERO=r"""<section id="ef630HeroPreview" aria-label="Live hero preview"><div id="ef630HeroScene" aria-hidden="true"></div><div class="ef630-stage-top"><span class="ef630-stage-eyebrow">Live character</span><strong id="ef630HeroLabel">Choose a character</strong><p id="ef630PreviewStatus" role="status" aria-live="polite">Choose a hero.</p></div><div class="ef630-stage-bottom"><button id="ef630PreviewConnect" type="button" hidden>Connect Drive in Projects</button><div class="ef630-rotate"><button id="ef630RotateLeft" type="button" aria-label="Rotate preview left">↶</button><small>Rotate live view</small><button id="ef630RotateRight" type="button" aria-label="Rotate preview right">↷</button></div></div></section>"""
# Keep Drive preview byte cache scoped to menu openness and authorization epoch.
# No files, OAuth tokens or model IDs are exposed. Original provider calls remain
# compatible; only preview reads receive a signal and keepBytes.
CACHE=r""" let ef630MenuPreviewCache=null;
 const menuCacheValid=()=>!!ef630MenuPreviewCache&&ef630MenuPreviewCache.generation===epoch&&connected();
 const clearMenuPreview=()=>{ef630MenuPreviewCache=null;};
 function beginMenuPreview(){if(!menuCacheValid())ef630MenuPreviewCache={generation:epoch,entries:new Map()};}
 function menuPreviewStatus(){return {active:menuCacheValid(),count:menuCacheValid()?ef630MenuPreviewCache.entries.size:0,bytes:menuCacheValid()?[...ef630MenuPreviewCache.entries.values()].reduce((n,v)=>n+v.bytes.byteLength,0):0};}
 function validateGuardian(d,pin){
  if(d?.schema!=='swyrl-model-atelier-v1'||d.parts?.length!==1||d.rigging?.bones?.length!==pin.bones||Object.keys(d.rigging?.clips||{}).length!==pin.clips||d.parts[0].topologyMesh?.indices?.length!==pin.triangles*3)return false;
  if(window.SWYRL_ENGINE_CLOTH_RIG_489?.validate(d.rigging)!==true)throw Error('SE621 animation-capacity runtime or a valid native rig is required.');
  return window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(d)===true&&window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate?.(d)===true;
 }
 """
old_load="""loadGuardianCharacter:async(role,onProgress)=>{
  const pin=Object.hasOwn(efGuardianPins,role)?efGuardianPins[role]:null;if(!pin)throw Error('Unknown Lanternreach guardian asset role');
  const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');
  const file=await provider.findPinnedNative(pin);
  const result=await provider.read(file.id,d=>{
   if(d?.schema!=='swyrl-model-atelier-v1'||d.parts?.length!==1||d.rigging?.bones?.length!==pin.bones||Object.keys(d.rigging?.clips||{}).length!==pin.clips||d.parts[0].topologyMesh?.indices?.length!==pin.triangles*3)return false;
   if(window.SWYRL_ENGINE_CLOTH_RIG_489?.validate(d.rigging)!==true)throw Error('SE621 animation-capacity runtime or a valid native rig is required.');
   return window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(d)===true&&window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate?.(d)===true;
  },onProgress);
  if(generation!==epoch||!connected())throw Error('Drive authorization changed.');
  if(Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Unexpected guardian asset revision.');
  return result.model;
 }"""
new_load=r"""beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:async(role,onProgress,{signal,preview=false}={})=>{
  const pin=Object.hasOwn(efGuardianPins,role)?efGuardianPins[role]:null;if(!pin)throw Error('Unknown Lanternreach guardian asset role');
  const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');
  signal?.throwIfAborted();
  const file=await provider.findPinnedNative(pin,{signal});
  signal?.throwIfAborted();
  if(generation!==epoch||!connected())throw Error('Drive authorization changed.');
  const cache=menuCacheValid()&&['character','aeloria'].includes(role)?ef630MenuPreviewCache:null;
  const cached=cache?.entries.get(role),validate=d=>validateGuardian(d,pin);
  if(cached&&cached.id===file.id&&cached.version===file.version&&cached.bytes.byteLength===pin.size&&file.sha256Checksum?.toLowerCase()===pin.sha256){
   onProgress?.({phase:'verify',loaded:pin.size,total:pin.size});
   const model=provider.parseModel(new TextDecoder('utf-8',{fatal:true}).decode(cached.bytes),validate);
   signal?.throwIfAborted();if(generation!==epoch||!connected())throw Error('Drive authorization changed.');
   // Gameplay consumes the exact preview bytes and drops the cache immediately;
   // no private model bytes are persisted in browser storage or app state.
   if(!preview)cache.entries.delete(role);
   return model;
  }
  const result=await provider.read(file.id,validate,onProgress,{signal,keepBytes:!!cache&&preview});
  signal?.throwIfAborted();
  if(generation!==epoch||!connected())throw Error('Drive authorization changed.');
  if(Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Unexpected guardian asset revision.');
  if(cache&&preview&&menuCacheValid()&&ef630MenuPreviewCache===cache&&result.bytes?.byteLength===pin.size){
   cache.entries.delete(role);const sum=[...cache.entries.values()].reduce((n,v)=>n+v.bytes.byteLength,0);
   if(sum+pin.size<=48*1024*1024&&cache.entries.size<2)cache.entries.set(role,{id:file.id,version:result.metadata.version,bytes:result.bytes});
  }
  return result.model;
 }"""
for f in ('index.html','modeler.html'):
    p=OUT/f;s=p.read_text()
    s=once(s,'<style id="ef628GameMenuStyle">',STYLE+'<style id="ef628GameMenuStyle">')
    # Prepend behind original frame and add preview to selection grid.
    s=once(s,'id="ef628SinglePlayer" type="button">Single Player</button>','id="ef628SinglePlayer" type="button"><span class="ef630-floating-face">Single Player</span></button>')
    s=once(s,'<dialog id="ef628GameMenu" aria-labelledby="ef628MenuTitle">\n<div class="ef628-frame">','<dialog id="ef628GameMenu" aria-labelledby="ef628MenuTitle">'+MAIN+'\n<div class="ef628-frame">')
    s=once(s,'</section>\n<section class="ef628-section" id="ef628Creation">','</section>\n'+HERO+'\n<section class="ef628-section" id="ef628Creation">')
    s=once(s,'<footer id="ef628SelectFooter" class="ef628-bottom" hidden>','<footer id="ef628SelectFooter" class="ef628-bottom" hidden><span id="ef630CurrentSelection">Choose a saved character</span>')
    s=once(s,'window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadB09Town:',CACHE+'window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadB09Town:')
    s=once(s,old_load,new_load)
    s=once(s,"function disconnect(){\n  clearTimeout(expiryTimer);clearSession();","function disconnect(){\n  clearMenuPreview();window.dispatchEvent(new Event('swrlz:menu-preview-auth-invalidated'));clearTimeout(expiryTimer);clearSession();")
    s=once(s,"async function meta(id) {\n  const m=await (await request(query(ROOT+'/'+fileId(id),{fields:FIELDS}))).json();","async function meta(id,signal) {\n  const m=await (await request(query(ROOT+'/'+fileId(id),{fields:FIELDS}),{signal})).json();")
    s=once(s,'async function findPinnedNative(pin,{archive=false}={}){','async function findPinnedNative(pin,{archive=false,signal}={}){')
    # Exact pinned lookup only; generic Drive listing function remains unchanged.
    a=s.index('async function findPinnedNative(pin,');b=s.index(' function parseModel(raw,validate){',a)
    ss=s[a:b];ss=once(ss,'const body=await (await request(query(ROOT,params))).json();','signal?.throwIfAborted();const body=await (await request(query(ROOT,params),{signal})).json();');s=s[:a]+ss+s[b:]
    a=s.index('async function read(id,validate,onProgress=()=>{}){');b=s.index(' async function saveCopy(',a)
    ss=s[a:b]
    ss=once(ss,'async function read(id,validate,onProgress=()=>{}){\n  const before=await meta(id);','async function read(id,validate,onProgress=()=>{},{signal,keepBytes=false}={}){\n  signal?.throwIfAborted();const before=await meta(id,signal);')
    ss=once(ss,"request(query(ROOT+'/'+fileId(id),{alt:'media'}));","request(query(ROOT+'/'+fileId(id),{alt:'media'}),{signal});")
    ss=once(ss,'try{for(;;){const {done,value}=await reader.read();','try{for(;;){signal?.throwIfAborted();const {done,value}=await reader.read();')
    ss=once(ss,'const after=await meta(id);','signal?.throwIfAborted();const after=await meta(id,signal);')
    ss=once(ss,"return {model:parseModel(new TextDecoder('utf-8',{fatal:true}).decode(bytes),validate),metadata:after};","signal?.throwIfAborted();return {model:parseModel(new TextDecoder('utf-8',{fatal:true}).decode(bytes),validate),metadata:after,...(keepBytes?{bytes}: {})};")
    s=s[:a]+ss+s[b:]
    p.write_text(s)
js=OUT/MODULE;s=js.read_text()
factory=Path(__file__).with_name('emberfall_menu_scene.js').read_text()
s=once(s,'(function ef628GameMenu(){',factory+'\n(function ef628GameMenu(){')
s=once(s,"if(!dialog||!form)return;\n let profiles=[]","if(!dialog||!form)return;\n const visual=ef630CreateMenuVisual(dialog);let previewChoice=null;\n let profiles=[]")
s=once(s,"function render(){\n  const list=","""function updatePreview(){
  const profile=profiles.find(p=>p.id===selected),hero=previewChoice||profile?.hero||form.querySelector('input[name=ef628HeroClass]:checked')?.value||'nyx';
  q('ef630CurrentSelection').textContent=profile?'Starting as '+profile.name+' · '+heroLabels[profile.hero]:'Choose a saved character';
  if(screen==='select'&&!busy)visual.select(hero,previewChoice?heroLabels[hero]+' · creation preview':profile?profile.name+' · '+heroLabels[hero]:heroLabels[hero]);
 }
 function render(){
  const list=""")
s=once(s,"if(write(profiles,p.id)){status(p.name+' selected.');render();","if(write(profiles,p.id)){previewChoice=null;status(p.name+' selected.');render();")
s=once(s,"for(const id of ['ef628Exit','ef628Back','ef628SinglePlayer','ef628B09','ef628NewCharacter'])q(id).disabled=busy;","for(const id of ['ef628Exit','ef628Back','ef628SinglePlayer','ef628B09','ef628NewCharacter'])q(id).disabled=busy;updatePreview();")
s=once(s,"screen=which;dialog.setAttribute('aria-labelledby'","screen=which;previewChoice=null;dialog.dataset.ef630Screen=which;q('ef630MainScene').hidden=which!=='main';dialog.setAttribute('aria-labelledby'")
s=once(s,"q('ef628SelectFooter').hidden=which!=='select';\n  if(which==='select')","q('ef628SelectFooter').hidden=which!=='select';visual.show(which);\n  if(which==='select')")
s=once(s,"if(busy)return;\n  dialog.close();if(priorFocus","if(busy)return;\n  visual.close();dialog.close();if(priorFocus")
s=once(s,"dialog.showModal();show('main');","dialog.showModal();visual.open();show('main');")
s=once(s,"creation(opening);if(opening)form.querySelector('input:checked')?.focus();else q('ef628NewCharacter').focus()};","creation(opening);previewChoice=opening?(form.querySelector('input:checked')?.value||'nyx'):null;updatePreview();if(opening)form.querySelector('input:checked')?.focus();else q('ef628NewCharacter').focus()};\n form.addEventListener('change',e=>{if(e.target?.name==='ef628HeroClass'){previewChoice=e.target.value;updatePreview()}});\n q('ef630PreviewConnect').onclick=()=>{close();q('projectHub').classList.add('show');q('se170-tab-mine')?.click();q('seDriveTab-drive')?.click()};")
s=once(s,"if(write([...profiles,p],p.id)){q('ef628Name').value='';","if(write([...profiles,p],p.id)){previewChoice=null;q('ef628Name').value='';")
s=once(s,"busy=true;status('Preparing '+selectedProfile.name","busy=true;visual.close({keepCache:true});status('Preparing '+selectedProfile.name")
s=once(s,"busy=false;dialog.close();\n   beginPlay();","busy=false;visual.close();dialog.close();\n   beginPlay();")
s=once(s,"if(!ef194.session||!playing){dialog.showModal();show('select');","if(!ef194.session||!playing){dialog.showModal();visual.open();show('select');")
s=once(s,"finally{clearInterval(timer);busy=false;render()}","finally{clearInterval(timer);busy=false;if(dialog.open){visual.resume(screen,selectedProfile.hero,selectedProfile.name+' · '+heroLabels[selectedProfile.hero]);}render()}")
s=once(s,"window.addEventListener('storage',event=>{if(event.key===key","dialog.addEventListener('close',()=>{if(!dialog.open)visual.close()});window.addEventListener('pagehide',()=>visual.close());\n window.addEventListener('storage',event=>{if(event.key===key")
s=once(s,"presentation:document.body.classList.contains('ef628-game-session'),profiles:","presentation:document.body.classList.contains('ef628-game-session'),visual:visual.inspect(),profiles:")
# Avoid running two expensive visible renderers while the full-screen modal
# is present. Keep the existing simulation/scene state and XR branch intact,
# and do not feed false zero-frame telemetry into auto-performance.
s=once(s,'else if(shouldRenderFrame(frameNow)){renderer.render(scene,camera);se189Rendered=true}se189TrackMainFrame(frameNow,se189RenderStart,se189Rendered);se190CountSubmittedFrame(performance.now(),se189Rendered)', 'else if(!document.getElementById("ef628GameMenu")?.open&&shouldRenderFrame(frameNow)){renderer.render(scene,camera);se189Rendered=true}if(!document.getElementById("ef628GameMenu")?.open||renderer.xr.isPresenting){se189TrackMainFrame(frameNow,se189RenderStart,se189Rendered);se190CountSubmittedFrame(performance.now(),se189Rendered)}')
s=once(s,'if(!se340ModelBridge.isBorrowed()&&(!atelierHDEnabled||atelierHDDirty||atelierAssemblyPlaying)){!se340ModelBridge.isBorrowed()&&renderer2.render(world,camera2);atelierHDDirty=false}raf=requestAnimationFrame(loop)', 'if(!document.getElementById("ef628GameMenu")?.open&&!se340ModelBridge.isBorrowed()&&(!atelierHDEnabled||atelierHDDirty||atelierAssemblyPlaying)){!se340ModelBridge.isBorrowed()&&renderer2.render(world,camera2);atelierHDDirty=false}raf=requestAnimationFrame(loop)')
js.write_text(s)
assert (OUT/'modeler.html').read_bytes()==(OUT/'index.html').read_bytes()
print('SE630 preview candidate',hashlib.sha256(js.read_bytes()).hexdigest())
