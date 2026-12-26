#!/usr/bin/env python3
"""SE631 owner-private stage integration on exact SE630 overlay; no asset bytes."""
import sys,shutil
from pathlib import Path
SRC,OUT=map(Path,sys.argv[1:3]); assert SRC.resolve()!=OUT.resolve()
if OUT.exists(): raise SystemExit('Output overlay already exists')
shutil.copytree(SRC,OUT)
def once(s,a,b):
    if s.count(a)!=1: raise SystemExit(f'Expected one exact anchor {a[:120]!r}, got {s.count(a)}')
    return s.replace(a,b,1)
# Use the existing verified Drive provider and native document validators, with
# a separate small pin that never enters the character-byte cache or game state.
loader=r'''loadMenuStage:async({signal}={})=>{
  const pin={name:'Emberfall-Hollow-Sun-Menu-Stage-R01.swyrl.json',size:3099918,sha256:'d2d6e9d000a32b9137dc02b322522e9a5c8ed396cccb494093ae527d05f3ab0e'};
  const generation=epoch;if(!menuCacheValid())throw Error('Connect Google Drive first.');
  const file=await provider.findPinnedNative(pin,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid())throw Error('Drive authorization changed.');
  const valid=d=>d?.schema==='swyrl-model-atelier-v1'&&!d.rigging&&d.menuStage?.schema==='swyrl-menu-stage-v1'&&d.menuStage.revision==='R01-menu'&&d.menuStage.heroFacesPositiveZ===true&&JSON.stringify(d.menuStage.heroAnchor)==='[0,0,0]'&&d.parts?.length===51&&d.parts.every(p=>p.kind==='topologyMesh'&&!p.skinning)&&d.parts.reduce((a,p)=>a+(p.topologyMesh?.indices?.length||0),0)===99054&&new Set(d.parts.map(p=>p.uvPaintPNG).filter(Boolean)).size===6&&window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(d)===true&&window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate?.(d)===true;
  const r=await provider.read(file.id,valid,undefined,{signal});signal?.throwIfAborted();
  if(generation!==epoch||!menuCacheValid()||Number(r.metadata.size)!==pin.size||r.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Menu stage revision or authorization changed.');
  return r.model;
 },'''
for f in ('index.html','modeler.html'):
    p=OUT/f;s=p.read_text();s=once(s,'},beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:', '},'+loader+'beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:')
    s=once(s,'<style id="ef630MenuVisualStyle">','<style id="ef631OwnerStageStyle">@media(max-width:700px) and (orientation:portrait){#ef628GameMenu[data-ef631-stage=native] #ef630HeroPreview{min-height:clamp(360px,48dvh,450px);max-height:55dvh}#ef628GameMenu[data-ef631-stage=native] #ef628Creation{padding:12px}#ef628GameMenu[data-ef631-stage=native] #ef628Name{font-size:16px}}</style><style id="ef630MenuVisualStyle">')
    p.write_text(s)
p=OUT/'swrlz-engine-v11.552.js';s=p.read_text()
s=once(s,' let created=0,disposed=0,heroCreated=0,heroDisposed=0,requests=0,cancelled=0,frameCount=0,lastStats=',r''' let stageVisual=null,stagePending=null,stageController=null,stageAttempted=false,stageReport=null,stageRequests=0,stageCreated=0,stageDisposed=0,stageCancelled=0,stageMode='fallback';
 let created=0,disposed=0,heroCreated=0,heroDisposed=0,requests=0,cancelled=0,frameCount=0,lastStats=''')
helper=r''' function setStageMode(native){
  stageMode=native?'native':'fallback';dialog.dataset.ef631Stage=stageMode;sceneObjects?.useNative?.(native);
 }
 function attachStage(){
  if(!active||!sc||!stageVisual)return;
  stageVisual.root.removeFromParent();sc.add(stageVisual.root);setStageMode(true);
 }
 function disposeStage(){
  if(stageController){stageController.abort();stageController=null;stageCancelled++;}
  for(const visual of new Set([stagePending,stageVisual].filter(Boolean))){visual.root.removeFromParent();visual.dispose();stageDisposed++;}
  stagePending=null;stageVisual=null;stageReport=null;setStageMode(false);
 }
 async function requestStage(){
  if(stageVisual){attachStage();return;}
  if(stageAttempted||!active||!gl||!window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active)return;
  stageAttempted=true;const c=new AbortController();stageController=c;stageRequests++;
  let visual=null;
  try{
   let d=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadMenuStage({signal:c.signal});
   if(!active||stageController!==c||c.signal.aborted)return;
   visual=efNativeActorVisual(THREE,d);d=null;stagePending=visual;stageCreated++;
   // The pin has six prebounded source images; this budget retains the 768px
   // source maximum, and the actual decoded bytes must remain under 12 MiB.
   const r=await visual.loadTextures(64*1024*1024);
   if(!active||stageController!==c||c.signal.aborted)return;
   if(r.loaded!==6||r.failed||r.estimatedBytes>12*1024*1024)throw Error('Owner stage texture budget/validation failed');
   stagePending=null;stageVisual=visual;stageReport=r;attachStage();draw(true);
  }catch(e){
   if(stagePending===visual&&visual){visual.root.removeFromParent();visual.dispose();stagePending=null;stageDisposed++;}
   if(stageController===c)setStageMode(false);
  }finally{if(stageController===c)stageController=null;}
 }
'''
s=once(s,' function disposeScene(){\n  if(!sc)return;',helper+''' function disposeScene(){
  if(!sc)return;
  // Keep the one native stage visual alive across title/select, detached from
  // old scene traversal. It is disposed only on menu close/auth invalidation.
  stageVisual?.root.removeFromParent();''')
s=once(s,'stopDrawing();cancelLoad();disposeScene();observer?.disconnect();','stopDrawing();cancelLoad();disposeStage();disposeScene();observer?.disconnect();')
s=once(s,'e.preventDefault();contextLost=true;stopDrawing();cancelLoad();','e.preventDefault();contextLost=true;stopDrawing();cancelLoad();disposeStage();')
# Retain background mountains and sky, but hide all primitive shrine pieces
# when the actual authored stage is available. Add only the animated portal FX
# behind the authored eclipse relic, not substitute geometry.
s=once(s,'sky(s);const m=mats();const world=new THREE.Group();s.add(world);','sky(s);const m=mats();const world=new THREE.Group(),horizon=new THREE.Group();s.add(world,horizon);')
s=once(s,'mountain(world,m,-29+i*5.4','mountain(horizon,m,-29+i*5.4')
s=once(s,'mountain(world,m,-23+i*5','mountain(horizon,m,-23+i*5')
s=once(s,'const portal=mesh(world,new THREE.CircleGeometry(1.56,48),portalMat,0,2.54,gateZ+.005);',r'''const portal=mesh(world,new THREE.CircleGeometry(1.56,48),portalMat,0,2.54,gateZ+.005);
  const nativeFX=new THREE.Group();nativeFX.visible=false;s.add(nativeFX);
  const nativePortalMat=portalMat.clone();nativePortalMat.fragmentShader=nativePortalMat.fragmentShader.replace('*.78','*.36');
  mesh(nativeFX,new THREE.CircleGeometry(.94,48),nativePortalMat,0,2.23,-3.04);''')
s=once(s,'return {scene:s,camera,animate(seconds,still){const q=still?0:seconds;const portrait=host?.clientHeight>host?.clientWidth;\n    camera.position.set(6.7+Math.sin(q*.13)*.45,portrait?3.8:3.75,portrait?13.2:10.9);camera.lookAt(portrait?.1:-1.5,portrait?2.1:1.9,-1.15);\n    portalMat.uniforms.time.value=q;',r'''return {scene:s,camera,useNative(native){world.visible=!native;nativeFX.visible=native;},animate(seconds,still){const q=still?0:seconds;const portrait=host?.clientHeight>host?.clientWidth;
    if(nativeFX.visible){camera.fov=portrait?49:47;camera.position.set((portrait?.0:.55)+Math.sin(q*.13)*.18,2.25,portrait?6.4:6.1);camera.lookAt(portrait?0:-1.23,1.78,-.5);}
    else{camera.fov=48;camera.position.set(6.7+Math.sin(q*.13)*.45,portrait?3.8:3.75,portrait?13.2:10.9);camera.lookAt(portrait?.1:-1.5,portrait?2.1:1.9,-1.15);}
    camera.updateProjectionMatrix();nativePortalMat.uniforms.time.value=q;portalMat.uniforms.time.value=q;''')
# Author's original moonseal is at Y=0. Center hero there; camera from +Z.
s=once(s,'return {scene:s,camera,heroMount,animate(seconds,still){\n    const a=.16+turn+(still?0:Math.sin(seconds*.20)*.09),portrait=host?.clientHeight>host?.clientWidth;\n    const radius=portrait?3.92:4.20;\n    camera.position.set(Math.sin(a)*radius,1.67,Math.cos(a)*radius);camera.lookAt(wanted===\'aeloria\'?-.16:0,1.23,0);',r'''return {scene:s,camera,heroMount,useNative(native){world.visible=!native;heroMount.position.y=native?0:.23;},animate(seconds,still){
    const native=!world.visible,portrait=host?.clientHeight>host?.clientWidth;
    const a=(native?0:.16)+turn+(still?0:Math.sin(seconds*.20)*(native?.045:.09));
    const radius=native?(portrait?5.20:5.40):(portrait?3.92:4.20);
    camera.fov=native?38:38;camera.position.set(Math.sin(a)*radius,1.65,Math.cos(a)*radius);camera.lookAt(wanted==='aeloria'?-.16:0,native?1.52:1.23,native?-.38:0);camera.updateProjectionMatrix();''')
s=once(s,'resize();sceneObjects.animate(0,reduce.matches);return true;','resize();setStageMode(false);if(stageVisual)attachStage();sceneObjects.animate(0,reduce.matches);return true;')
s=once(s,'if(ready&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)',"if((stageVisual||stagePending||stageController)&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)disposeStage();\n  if(ready&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true)")
s=once(s,"window.addEventListener('swrlz:menu-preview-auth-invalidated',()=>{if(active&&mode==='select'){cancelLoad();status('Connect your authorized Drive in Projects to preview this hero.',true);draw(true)}});", "window.addEventListener('swrlz:menu-preview-auth-invalidated',()=>{disposeStage();if(active&&mode==='select'){cancelLoad();status('Connect your authorized Drive in Projects to preview this hero.',true);}if(active)draw(true)});")
s=once(s,"if(which==='select'){label.textContent='Choose a character';status('Choose a hero to preview the actual model.');}\n  startDrawing();", "if(which==='select'){label.textContent='Choose a character';status('Choose a hero to preview the actual model.');}\n  startDrawing();void requestStage();")
s=once(s,"function open(){active=true;cacheStart();frameCountSession=0;wanted='';wantedLabel='';}","function open(){active=true;cacheStart();stageAttempted=false;frameCountSession=0;wanted='';wantedLabel='';}")
s=once(s,"function resume(which,key,description){active=true;cacheStart();wanted='';show(which);", "function resume(which,key,description){active=true;cacheStart();stageAttempted=false;wanted='';show(which);")
s=once(s,'textureReport:lastReport,cache:window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()||null})};','textureReport:lastReport,stageAsset:{mode:stageMode,ready:!!stageVisual,loading:!!stageController,requests:stageRequests,created:stageCreated,disposed:stageDisposed,cancelled:stageCancelled,parts:stageVisual?51:0,triangles:stageVisual?33018:0,textureReport:stageReport},cache:window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()||null})};')
p.write_text(s)
