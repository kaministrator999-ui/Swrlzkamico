#!/usr/bin/env python3
"""SE632: exact original town-square selector and independent class intros."""
import sys,shutil
from pathlib import Path
SRC,OUT=map(Path,sys.argv[1:3]);assert SRC.resolve()!=OUT.resolve() and not OUT.exists();shutil.copytree(SRC,OUT)
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(f'Expected one anchor ({s.count(a)}): {a[:120]!r}')
    return s.replace(a,b,1)
# Keep native JSON importer strict. The only auxiliary parser is a separate
# bounded SHA-pinned read method for menu intro documents; it never saves,
# imports, or modifies an original native hero. Share verified stream checks.
aux=r''' async function readPinnedMenuIntro(pin,validate,{signal}={}){
  if(!pin||!Number.isSafeInteger(pin.size)||pin.size<1||pin.size>1024*1024)throw Error('Invalid menu intro pin.');
  const file=await findPinnedNative(pin,{signal});signal?.throwIfAborted();
  const parser=(raw,valid)=>{const d=JSON.parse(raw);if(d?.schema!=='swyrl-menu-hero-clip-v1'||!valid(d))throw Error('Invalid menu-only intro document.');return d;};
  const r=await readVerified(file.id,validate,undefined,{signal},parser,1024*1024);
  if(Number(r.metadata.size)!==pin.size||r.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Menu intro revision changed.');
  return r.model;
 }
'''
loader=r'''loadTownMenuStage:async({signal}={})=>{
  const pin={name:'Emberfall-Lanternreach-Character-Stage-R02.swyrl.json',size:4382360,sha256:'d1b7204debe47c32da5fee198ed467db8a1e31aefd8a0ff1dc14c921412988a7'};
  const generation=epoch;if(!menuCacheValid())throw Error('Connect Google Drive first.');
  const file=await provider.findPinnedNative(pin,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid())throw Error('Drive authorization changed.');
  // The original plaza tile has repeated UVs beyond the editable Forge cap
  // (25.8333). This exact pinned static renderer is not an editable import.
  // Retain authored UVs, and independently bound every mesh/index/UV here.
  const staticPart=p=>{const t=p?.topologyMesh,n=t?.positions?.length/3;if(p?.kind!=='topologyMesh'||p.skinning||!Array.isArray(t?.positions)||!Number.isInteger(n)||n<3||n>300000||!t.positions.every(v=>Number.isFinite(v)&&Math.abs(v)<=100)||!Array.isArray(t.uvs)||t.uvs.length!==n*2||!t.uvs.every(v=>Number.isFinite(v)&&Math.abs(v)<=32)||!Array.isArray(t.indices)||!t.indices.length||t.indices.length%3||!t.indices.every(v=>Number.isInteger(v)&&v>=0&&v<n))return false;for(let i=0;i<t.indices.length;i+=3)if(t.indices[i]===t.indices[i+1]||t.indices[i]===t.indices[i+2]||t.indices[i+1]===t.indices[i+2])return false;return true;};
  const valid=d=>d?.schema==='swyrl-model-atelier-v1'&&!d.rigging&&d.menuStage?.heroFront==='+Z'&&JSON.stringify(d.menuStage.heroAnchor)==='[0,0,0]'&&d.menuStage.sourceSHA256==='04ee70fa5d139804c4af88f3e280a4168b6a74cf47d6df50bae3680a9b0241d4'&&d.parts?.length===99&&d.parts.every(p=>staticPart(p)&&(!p.uvPaintPNG||(p.uvPaintSourceW>0&&p.uvPaintSourceW<=1024&&p.uvPaintSourceH>0&&p.uvPaintSourceH<=1024)))&&d.parts.reduce((a,p)=>a+(p.topologyMesh?.indices?.length||0),0)===102474&&new Set(d.parts.map(p=>p.uvPaintPNG).filter(Boolean)).size===15&&window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(d)===true;
  const r=await provider.read(file.id,valid,undefined,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid()||Number(r.metadata.size)!==pin.size||r.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Town stage revision or authorization changed.');
  return r.model;
 },loadMenuHeroIntro:async(hero,{signal}={})=>{
  const pins={nyx:{name:'Nyxen-R11-Shadowstep-Menu-Intro-R02.json',size:168543,sha256:'d9aa907753006b4bd47ca8b861b63e4c8ac7fd74893f0ad413fe57aa6949d54e',base:'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e',clip:'menu_nyx_shadowstep'},aeloria:{name:'Aeloria-R34-Menu-Dragon-Regal-Intro-R02.json',size:60707,sha256:'067d36471f04d0be7ebc5d7a45a9b2c6c4e8dfe9fc5b39a668689841f6083fcf',base:'33ebee638376f42dd0d522d505284384cfb446a8ce24dbc02e82d623b3fd7026',clip:'menu_dragon_regal_intro_r02'}};
  const pin=Object.hasOwn(pins,hero)?pins[hero]:null;if(!pin)throw Error('Unknown menu intro role.');
  const generation=epoch;if(!menuCacheValid())throw Error('Connect Google Drive first.');
  const valid=d=>d.hero===hero&&d.baseSha256===pin.base&&d.clipId===pin.clip&&d.clip?.loop===false&&Number.isFinite(d.clip.duration)&&d.clip.duration>0&&d.clip.duration<=5&&Array.isArray(d.clip.timeline)&&d.clip.timeline.length>=2&&d.clip.timeline.length<=128;
  const d=await provider.readPinnedMenuIntro(pin,valid,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid())throw Error('Drive authorization changed.');
  return d;
 },loadMenuHeroIdle:async(hero,{signal}={})=>{
  if(hero!=='nyx')throw Error('Unknown menu idle role.');
  const pin={name:'Nyxen-R11-Shadowstep-Menu-Idle-R02.json',size:55203,sha256:'6c634b106e50d6dc5d95e107a9b342dc26a5d2adfd66ca37c352fa2a33a5bd9c'};
  const generation=epoch;if(!menuCacheValid())throw Error('Connect Google Drive first.');
  const valid=d=>d.hero==='nyx'&&d.baseSha256==='8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e'&&d.clipId==='menu_nyx_shadow_idle'&&d.clip?.loop===true&&Number.isFinite(d.clip.duration)&&d.clip.duration>0&&d.clip.duration<=6&&Array.isArray(d.clip.timeline)&&d.clip.timeline.length>=2&&d.clip.timeline.length<=128;
  const d=await provider.readPinnedMenuIntro(pin,valid,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid())throw Error('Drive authorization changed.');return d;
 },'''
for f in ('index.html','modeler.html'):
    p=OUT/f;s=p.read_text()
    s=once(s,' async function read(id,validate,onProgress=()=>{},{signal,keepBytes=false}={}){',''' async function read(id,validate,onProgress=()=>{},options={}){return readVerified(id,validate,onProgress,options,parseModel,LIMIT);}
 async function readVerified(id,validate,onProgress=()=>{},{signal,keepBytes=false}={},parser,limit){''')
    s=once(s,"if(!eligible(before))throw Error('Only authorized native JSON files up to 200 MiB can be opened.');","if(!eligible(before)||Number(before.size)>limit)throw Error(limit===LIMIT?'Only authorized native JSON files up to 200 MiB can be opened.':'Only authorized menu intro JSON up to 1 MiB can be opened.');")
    s=once(s,"return {model:parseModel(new TextDecoder('utf-8',{fatal:true}).decode(bytes),validate),metadata:after,...(keepBytes?{bytes}: {})};","return {model:parser(new TextDecoder('utf-8',{fatal:true}).decode(bytes),validate),metadata:after,...(keepBytes?{bytes}: {})};")
    s=once(s,' async function saveCopy(name,model,validate){',aux+' async function saveCopy(name,model,validate){')
    s=once(s,'return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize,findPinnedNative});','return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize,findPinnedNative,readPinnedMenuIntro});')
    s=once(s,'},beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:', '},'+loader+'beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:')
    s=once(s,'<style id="ef631OwnerStageStyle">','<style id="ef632TownSelectStyle">@media(max-width:700px) and (orientation:portrait){#ef628GameMenu[data-ef632-stage=town] #ef630HeroPreview{min-height:clamp(380px,49dvh,460px);max-height:55dvh}#ef628GameMenu[data-ef632-stage=town] .ef630-stage-top{background:linear-gradient(#111822e8,#11182200)}} </style><style id="ef631OwnerStageStyle">')
    p.write_text(s)
p=OUT/'swrlz-engine-v11.552.js';s=p.read_text()
s=once(s," let stageVisual=null,stagePending=null,stageController=null,stageAttempted=false,stageReport=null,stageRequests=0,stageCreated=0,stageDisposed=0,stageCancelled=0,stageMode='fallback';",r''' const stageSlots={gate:{visual:null,pending:null,controller:null,attempted:false,report:null,requests:0,created:0,disposed:0,cancelled:0},town:{visual:null,pending:null,controller:null,attempted:false,report:null,requests:0,created:0,disposed:0,cancelled:0}};
 let stageMode='fallback',stageKind=null;
 const introCache=new Map(),idleCache=new Map(),invalidIdlePairs=new Set();let menuIdleId=null,idleRequests=0,introController=null,introQueued=false,introConsumed=false,introPlaying=null,introRig=null,introPhase='idle',introStarted=0,introCompleted=0,introCancelled=0,introInterrupted=0,introRequests=0;''')
# Two small retained visuals scoped to the current open menu; only current mode
# attaches. Gate can fall back for select if town is missing. Both disposed on exit.
a=s.index(' function setStageMode(native){');b=s.index(' function disposeScene(){',a)
s=s[:a]+r''' function setStageMode(kind){
  stageKind=kind||null;stageMode=kind?'native':'fallback';dialog.dataset.ef631Stage=stageMode;dialog.dataset.ef632Stage=kind||'fallback';sceneObjects?.useNative?.(!!kind,kind);
 }
 function detachStages(){for(const slot of Object.values(stageSlots))slot.visual?.root.removeFromParent();}
 function attachStage(){
  if(!active||!sc)return;
  const kind=mode==='select'&&stageSlots.town.visual?'town':stageSlots.gate.visual?'gate':null;
  detachStages();if(kind)sc.add(stageSlots[kind].visual.root);setStageMode(kind);
 }
 function resetStageAttempts(){for(const slot of Object.values(stageSlots))slot.attempted=false;}
 function disposeStage(){
  for(const slot of Object.values(stageSlots)){
   if(slot.controller){slot.controller.abort();slot.controller=null;slot.cancelled++;}
   for(const visual of new Set([slot.pending,slot.visual].filter(Boolean))){visual.root.removeFromParent();visual.dispose();slot.disposed++;}
   slot.pending=null;slot.visual=null;slot.report=null;
  }setStageMode(null);
 }
 async function requestStage(){
  if(!active||!gl||!window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active)return;
  attachStage();const kind=mode==='select'?'town':'gate',slot=stageSlots[kind];
  if(slot.visual||slot.attempted)return;
  slot.attempted=true;const c=new AbortController();slot.controller=c;slot.requests++;let visual=null;
  try{
   const assets=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;let d=kind==='town'?await assets.loadTownMenuStage({signal:c.signal}):await assets.loadMenuStage({signal:c.signal});
   if(!active||slot.controller!==c||c.signal.aborted)return;
   visual=efNativeActorVisual(THREE,d);d=null;slot.pending=visual;slot.created++;
   // Exact pinned source image dimensions bound actual decoded bytes; cap
   // retains the native 768px maps. Combined conservative texture estimate is <=36 MiB portrait and <=48 MiB desktop.
   const r=await visual.loadTextures((kind==='town'&&!mobile.matches?160:64)*1024*1024);
   if(!active||slot.controller!==c||c.signal.aborted)return;
   if(r.loaded!==(kind==='town'?15:6)||r.failed||r.estimatedBytes>(kind==='town'?(mobile.matches?24:36):12)*1024*1024)throw Error('Owner stage texture validation failed');
   slot.pending=null;slot.visual=visual;slot.report=r;attachStage();draw(true);
  }catch(e){
   if(slot.pending===visual&&visual){visual.root.removeFromParent();visual.dispose();slot.pending=null;slot.disposed++;}
   if(slot.controller===c)attachStage();
  }finally{if(slot.controller===c)slot.controller=null;}
 }
 function stageDiagnostics(){
  const slots=Object.fromEntries(Object.entries(stageSlots).map(([kind,v])=>[kind,{ready:!!v.visual,loading:!!v.controller,requests:v.requests,created:v.created,disposed:v.disposed,cancelled:v.cancelled,textureReport:v.report}]));
  const v=stageKind?stageSlots[stageKind]:null,sum=k=>Object.values(stageSlots).reduce((n,x)=>n+x[k],0);
  return {mode:stageMode,kind:stageKind,ready:!!v?.visual,loading:Object.values(stageSlots).some(x=>!!x.controller),requests:sum('requests'),created:sum('created'),disposed:sum('disposed'),cancelled:sum('cancelled'),parts:v?(stageKind==='town'?99:51):0,triangles:v?(stageKind==='town'?34158:33018):0,textureReport:v?.report||null,slots,estimatedTextureBytes:Object.values(stageSlots).reduce((n,x)=>n+(x.report?.estimatedBytes||0),0)};
 }
''' +s[b:]
s=once(s,'stageVisual?.root.removeFromParent();','detachStages();')
s=once(s,'stopDrawing();cancelLoad();disposeStage();disposeScene();observer?.disconnect();','stopDrawing();cancelLoad();introCache.clear();idleCache.clear();invalidIdlePairs.clear();disposeStage();disposeScene();observer?.disconnect();')
s=once(s,"resize();setStageMode(false);if(stageVisual)attachStage();sceneObjects.animate(0,reduce.matches);return true;","resize();setStageMode(null);attachStage();sceneObjects.animate(0,reduce.matches);return true;")
s=once(s,"if((stageVisual||stagePending||stageController)&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)disposeStage();","if(Object.values(stageSlots).some(v=>v.visual||v.pending||v.controller)&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)disposeStage();")
s=once(s,"window.addEventListener('swrlz:menu-preview-auth-invalidated',()=>{disposeStage();if(active&&mode==='select')", "window.addEventListener('swrlz:menu-preview-auth-invalidated',()=>{introCache.clear();idleCache.clear();invalidIdlePairs.clear();disposeStage();if(active&&mode==='select')")
s=once(s,"function open(){active=true;cacheStart();stageAttempted=false;", "function open(){active=true;cacheStart();resetStageAttempts();")
s=once(s,"function resume(which,key,description){active=true;cacheStart();stageAttempted=false;", "function resume(which,key,description){active=true;cacheStart();resetStageAttempts();")
s=once(s,"stageAsset:{mode:stageMode,ready:!!stageVisual,loading:!!stageController,requests:stageRequests,created:stageCreated,disposed:stageDisposed,cancelled:stageCancelled,parts:stageVisual?51:0,triangles:stageVisual?33018:0,textureReport:stageReport}","stageAsset:stageDiagnostics(),intro:{phase:introPhase,active:introPlaying?.id||null,started:introStarted,completed:introCompleted,cancelled:introCancelled,interrupted:introInterrupted,requests:introRequests,cacheCount:introCache.size,idleCacheCount:idleCache.size,idleRequests,menuIdle:menuIdleId,loading:!!introController,queued:introQueued}")
# Portrait square framing: static authored town behind rotating hero, not
# rotating camera into missing distant geometry. Lights warm the actual plaza.
s=once(s,'s.add(new THREE.HemisphereLight(0xd1dafa,0x7b6472,2.25));light(s,0xffe1bf,3.15,[-3,5,4]);light(s,0xa6b7ff,2.2,[3,3,-5]);light(s,0xf8a3b3,.75,[-3,2,-2]);',r'''const hemisphere=new THREE.HemisphereLight(0xd1dafa,0x7b6472,2.25);s.add(hemisphere);const keyLight=light(s,0xffe1bf,3.15,[-3,5,4]),rimLight=light(s,0xa6b7ff,2.2,[3,3,-5]),fillLight=light(s,0xf8a3b3,.75,[-3,2,-2]);
  const warmLight=new THREE.PointLight(0xffbb72,0,5,2);warmLight.position.set(-1.7,1.7,0.3);s.add(warmLight);let selectKind=null;''')
s=once(s,"return {scene:s,camera,heroMount,useNative(native){world.visible=!native;heroMount.position.y=native?0:.23;},animate(seconds,still){",r'''return {scene:s,camera,heroMount,useNative(native,kind){world.visible=!native;heroMount.position.y=native?0:.23;selectKind=kind||null;heroMount.rotation.y=0;
    const town=kind==='town';hemisphere.color.setHex(town?0xeee5ce:0xd1dafa);hemisphere.groundColor.setHex(town?0x665060:0x7b6472);hemisphere.intensity=town?2.5:2.25;
    keyLight.color.setHex(town?0xffd8a4:0xffe1bf);keyLight.intensity=town?3.3:3.15;rimLight.color.setHex(town?0xbccdf0:0xa6b7ff);rimLight.intensity=town?1.5:2.2;fillLight.intensity=town?.5:.75;warmLight.intensity=town?4:0;
   },animate(seconds,still){''')
s=once(s,"const native=!world.visible,portrait=host?.clientHeight>host?.clientWidth;\n    const a=(native?0:.16)+turn+(still?0:Math.sin(seconds*.20)*(native?.045:.09));",r'''const native=!world.visible,portrait=host?.clientHeight>host?.clientWidth;
    if(selectKind==='town'){
      heroMount.rotation.y=-turn;const drift=still?0:Math.sin(seconds*.16)*.045;
      camera.fov=40;camera.position.set(drift,1.58,portrait?4.35:4.55);camera.lookAt(wanted==='aeloria'?-.10:0,1.25,-.10);camera.updateProjectionMatrix();return;
    }
    const a=(native?0:.16)+turn+(still?0:Math.sin(seconds*.20)*(native?.045:.09));''')
# One-shot clip lifecycle and rig-semantic validation. Cached only in the
# current open authorized menu, never in raw cached hero bytes or gameplay.
intro=r''' function baseIdleName(key){return key==='nyx'?'idle_armed_main_r02':'idle_regal_main';}
 function idleName(key){return key==='nyx'&&menuIdleId?menuIdleId:baseIdleName(key);}
 function rememberIntroRig(d,key){
  const ids=d.rigging?.bones?.map(b=>b.id)||[],start=d.rigging?.clips?.[baseIdleName(key)]?.timeline?.[0]?.pose||{},first=Object.fromEntries(ids.map(id=>[id,(start[id]||[0,0,0]).slice()]));
  introRig={ids,first,originalFirst:first};
 }
 function validateIntro(d,key,idle=false){
  const r=introRig,c=d?.clip,expected=idle?'menu_nyx_shadow_idle':key==='nyx'?'menu_nyx_shadowstep':'menu_dragon_regal_intro_r02';if(!r||d?.hero!==key||d.schema!=='swyrl-menu-hero-clip-v1'||d.clipId!==expected||typeof c?.label!=='string'||c.label.length>120||c.loop!==idle||!Number.isFinite(c.duration)||c.duration<=0||c.duration>(idle?6:5)||!Array.isArray(c.timeline)||c.timeline.length<2||c.timeline.length>128)return false;
  let previous=-1;const known=new Set(r.ids);
  const good=v=>Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<=Math.PI*2);
  for(const k of c.timeline){if(!Number.isFinite(k.time)||k.time<=previous||k.time>c.duration||!k.pose||Object.keys(k.pose).length!==known.size||!Object.keys(k.pose).every(id=>known.has(id)&&good(k.pose[id])))return false;previous=k.time;}
  if(c.timeline[0].time!==0||Math.abs(previous-c.duration)>1e-8)return false;
  const endpoint=idle?c.timeline[0].pose:r.first;return [c.timeline[0],c.timeline[c.timeline.length-1]].every(k=>r.ids.every(id=>k.pose[id].every((x,i)=>Math.abs(x-endpoint[id][i])<1e-7)));
 }
 async function applyMenuIdle(d,key,id,signal){
  if(key!=='nyx'||invalidIdlePairs.has(key))return;
  try{
   let auxiliary=idleCache.get(key);if(!auxiliary){idleRequests++;auxiliary=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadMenuHeroIdle(key,{signal});}
   if(signal.aborted||id!==serial||!active||mode!=='select')return;
   if(!validateIntro(auxiliary,key,true))throw Error('Invalid corrected menu idle.');
   idleCache.set(key,auxiliary);menuIdleId=auxiliary.clipId;d.rigging.clips[menuIdleId]=auxiliary.clip;
   introRig.first=Object.fromEntries(introRig.ids.map(id=>[id,auxiliary.clip.timeline[0].pose[id].slice()]));
  }catch(e){if(!signal.aborted&&id===serial)invalidIdlePairs.add(key);}
 }
 function revertMenuIdle(key){
  if(key!=='nyx'||!menuIdleId)return;invalidIdlePairs.add(key);idleCache.delete(key);introCache.delete(key);delete heroVisual.clips[menuIdleId];menuIdleId=null;if(introRig)introRig.first=introRig.originalFirst;heroVisual.resetAnimation(baseIdleName(key),reduce.matches);
 }
 function cancelIntro({playIdle=false}={}){
  if(introController){introController.abort();introController=null;introCancelled++;}
  if(introPlaying)introInterrupted++;introPlaying=null;introQueued=false;introPhase='idle';
  if(playIdle&&ready&&heroVisual){heroVisual.resetAnimation(idleName(heroKey),true);status('Live native model · authored idle');}
 }
 async function activateIntro(){
  if(!introQueued||introConsumed||!active||!ready||!heroVisual||mode!=='select')return;
  introQueued=false;introConsumed=true;
  if(reduce.matches){introPhase='reduced-motion';return;}
  if(heroKey==='nyx'&&!menuIdleId){introPhase='fallback';return;}
  const id=serial,key=heroKey,visual=heroVisual;let c=null;introPhase='loading';
  try{
   let d=introCache.get(key);
   if(!d){c=new AbortController();introController=c;introRequests++;d=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadMenuHeroIntro(key,{signal:c.signal});}
   if(!active||mode!=='select'||id!==serial||visual!==heroVisual||c?.signal.aborted||reduce.matches||window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)return;
   if(!validateIntro(d,key))throw Error('Intro does not match native rig and main idle.');
   introCache.set(key,d);visual.clips[d.clipId]=d.clip;
   if(!visual.resetAnimation(d.clipId))throw Error('Menu intro unavailable.');
   introPlaying={id:d.clipId,duration:d.clip.duration};introPhase='playing';introStarted++;status('Live native model · class intro');draw(true);
  }catch(e){if(active&&id===serial&&visual===heroVisual&&!c?.signal.aborted){revertMenuIdle(key);introPhase='fallback';status('Live native model · authored idle');}}
  finally{if(introController===c)introController=null;}
 }
'''
s=once(s,' function closeHero(){\n  if(heroVisual)',intro+' function closeHero(){\n  cancelIntro();introRig=null;menuIdleId=null;introConsumed=false;\n  if(heroVisual)')
s=once(s,"if(ready&&heroVisual&&!reduce.matches)heroVisual.animate(heroKey==='nyx'?'idle_armed_main_r02':'idle_regal_main',dt);",r'''if(ready&&heroVisual&&!reduce.matches){
   if(introPlaying){heroVisual.animate(introPlaying.id,dt);if((heroVisual.inspectAnimation()?.elapsed||0)>=introPlaying.duration){introPlaying=null;introPhase='idle';introCompleted++;heroVisual.resetAnimation(idleName(heroKey));status('Live native model · authored idle');}}
   else heroVisual.animate(idleName(heroKey),dt);
  }''')
s=once(s,"const paused=()=>{if(!active)return;if(document.hidden)stopDrawing();else startDrawing()};","const paused=()=>{if(!active)return;if(reduce.matches&&(introController||introPlaying||introQueued)){cancelIntro({playIdle:true});introConsumed=true;introPhase='reduced-motion';}if(document.hidden)stopDrawing();else startDrawing()};")
s=once(s,'function select(key,description){','function select(key,description,explicit=false){')
s=once(s,"wantedLabel=description||'';if(wanted===key&&(ready||controller||debounce))return;\n  wanted=key;cancelLoad();",r'''wantedLabel=description||'';if(wanted===key&&(ready||controller||debounce)){if(explicit&&!introConsumed){introQueued=true;if(ready)void activateIntro();}return;}
  wanted=key;cancelLoad();introQueued=explicit;''')
s=once(s,"visual=efNativeActorVisual(THREE,d,{nativeAvatarMaterial:true,aeloriaMotion:key==='aeloria'});d=null;heroCreated++;","rememberIntroRig(d,key);await applyMenuIdle(d,key,id,c.signal);if(id!==serial||c.signal.aborted||!active||mode!=='select')return;visual=efNativeActorVisual(THREE,d,{nativeAvatarMaterial:true,aeloriaMotion:key==='aeloria',menuMotion:true});d=null;heroCreated++;")
s=once(s,"status('Live native model · authored idle');draw(true);\n   }catch(e){","status('Live native model · authored idle');draw(true);void activateIntro();\n   }catch(e){")
# Menu-only smooth blend (does not affect gameplay, where flag is absent).
s=once(s,"if(options.aeloriaMotion){blendFrom=new Map([...bones].map(([id,b])=>[id,b.quaternion.clone()]));", "if(options.aeloriaMotion||options.menuMotion){blendFrom=new Map([...bones].map(([id,b])=>[id,b.quaternion.clone()]));")
s=once(s,"resetAnimation(name){if(options.aeloriaMotion)activeFrames=null;else active='';elapsed=0;return animate(name,0);}", "resetAnimation(name,immediate=false){if(options.aeloriaMotion||options.menuMotion)activeFrames=null;else active='';elapsed=0;return animate(name,0,immediate?.18:0);}")
s=once(s,"const clip=key==='nyx'?'idle_armed_main_r02':'idle_regal_main';\n    if(!visual.resetAnimation(clip))throw Error('Preview idle clip unavailable');","const clip=idleName(key);\n    if(!visual.resetAnimation(clip,reduce.matches))throw Error('Preview idle clip unavailable');")
# Explicit only: radio click even if already selected, keyboard change, and
# saved-profile click. Normal render, open, return, naming stay idle/no replay.
s=once(s,'function updatePreview(){\n  const profile=profiles.find','function updatePreview(explicit=false){\n  const profile=profiles.find')
s=once(s,"profile?profile.name+' · '+heroLabels[hero]:heroLabels[hero]);","profile?profile.name+' · '+heroLabels[hero]:heroLabels[hero],explicit);")
s=once(s,"function render(){\n  const list=q('ef628Profiles');","function render(explicit=false){\n  const list=q('ef628Profiles');")
s=once(s,"status(p.name+' selected.');render();list.querySelector","status(p.name+' selected.');render(true);list.querySelector")
s=once(s,"q(id).disabled=busy;updatePreview();\n }\n function creation", "q(id).disabled=busy;updatePreview(explicit);\n }\n function creation")
s=once(s,"form.addEventListener('change',e=>{if(e.target?.name==='ef628HeroClass'){previewChoice=e.target.value;updatePreview()}});", "const chooseClass=e=>{if(e.target?.name==='ef628HeroClass'){previewChoice=e.target.value;updatePreview(true)}};form.addEventListener('change',chooseClass);form.addEventListener('click',chooseClass);")
p.write_text(s)
