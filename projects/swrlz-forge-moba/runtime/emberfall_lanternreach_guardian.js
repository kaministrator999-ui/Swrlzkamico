// Lanternreach preparation is transactional: no scene mutation until all assets validate.
// Guardian revision uses the existing authored B08 collision and only approved avatar clips.
const efGuardianClips=Object.freeze({
 hero:{main:'idle_armed_main_r02',variants:[{clip:'idle_armed_watch_r02',weight:1},{clip:'idle_armed_settle_r02',weight:1},{clip:'idle_armed_guard_r02',weight:1}],walk:'walk_armed_refined_r01',run:'run_armed_refined_r02',sprint:'run_sprint_armed_refined_r02'},
 run:{main:'run_armed_refined_r02',wait:[6,12],variants:[{clip:'run_armed_scan_l_r03',weight:1},{clip:'run_armed_scan_r_r03',weight:1},{clip:'run_armed_focus_r03',weight:1}]},
 guardian:{main:'idle_regal_main',variants:[{clip:'idle_watchful_glance',weight:.4},{clip:'idle_staff_settle',weight:.35},{clip:'idle_cape_settle',weight:.25}]}
});
function efGuardianIdle(actor,spec,random=Math.random){
 const main=spec.main,variants=spec.variants;
 let active=main,phase=0,wait=0,last=null,count=0;
 // All four authored idles for each avatar share the same first/last pose exactly.
 // At a loop boundary switch without replaying legacy clips or showing a reset pose.
 const [minWait,maxWait]=spec.wait||[9,18];
 const resetWait=()=>minWait+(maxWait-minWait)*random();
 const duration=name=>actor.clips[name]?.duration;
 const valid=name=>Number.isFinite(duration(name))&&duration(name)>0;
 if(!valid(main)||!variants.every(v=>valid(v.clip)))throw Error('Missing approved idle clips');
 function choose(){
  const options=variants.filter(v=>v.clip!==last),sum=options.reduce((n,v)=>n+v.weight,0);
  let value=random()*sum;
  for(const v of options){value-=v.weight;if(value<0)return v.clip;}
  return options.at(-1).clip;
 }
 function reset(){active=main;phase=0;wait=resetWait();last=null;count=0;actor.resetAnimation(main);}
 function advance(dt){
  let remain=Math.max(0,Math.min(.25,Number(dt)||0));
  while(remain>1e-8){
   const piece=Math.min(remain,Math.max(0,duration(active)-phase));
   if(piece>0){actor.animate(active,piece);phase+=piece;remain-=piece;if(active===main)wait-=piece;}
   if(phase+1e-8<duration(active))break;
   phase=0;
   if(active===main){if(wait<=0){active=choose();last=active;count++;actor.resetAnimation(active);}}
   else{active=main;wait=resetWait();actor.resetAnimation(main);}
  }
 }
 reset();
 return {reset,advance,inspect:()=>({active,phase,wait,variantsPlayed:count})};
}
function efGuardianMove(collision,local,dx,dz,npc){
 // Preserve the original collision algorithm for all non-Guardian gameplay.
 // The stationary NPC has a conservative 0.9m radius; player radius remains authored.
 const clearance=.9+collision.radius,step=Math.max(.01,collision.radius*.4);
 const n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/step));let out=local.clone();
 const distance=p=>Math.hypot(p.x-npc.x,p.z-npc.z);
 for(let i=0;i<n;i++){
  const prior=distance(out);
  for(const [x,z] of [[dx/n,dz/n],[dx/n,0],[0,dz/n]]){
   if(Math.abs(x)+Math.abs(z)<1e-10)continue;
   const candidate=collision.move(out,x,z);
   const next=distance(candidate);
   if(next>=clearance-1e-6||(prior<clearance&&next>prior+1e-6)){out=candidate;break;}
  }
 }
 return out;
}
function efGuardianPlacement(collision){
 const p={x:3,z:147},y=collision.floor(p.x,p.z);
 if(y===null)throw Error('Guardian location has no authored walkable floor');
 for(const [dx,dz] of [[0,0],[.9,0],[-.9,0],[0,.6],[0,-.6]]){
  const floor=collision.floor(p.x+dx,p.z+dz,y);
  if(floor===null||Math.abs(floor-y)>.1||collision.blocked(p.x+dx,floor,p.z+dz))throw Error('Guardian placement is obstructed');
 }
 return [p.x,y,p.z];
}
async function efPrepareLanternreach(THREE,{loadCollision,onProgress=()=>{},variant='legacy'}={}){
 const provider=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;
 loadCollision=loadCollision||provider?.loadCollision;
 const upgraded=variant==='guardian';
 if(!provider||typeof loadCollision!=='function')throw Error('Lanternreach asset providers unavailable');
 if(upgraded&&typeof provider.loadGuardianCharacter!=='function')throw Error('SE621 and Guardian asset provider required');
 onProgress('Downloading and verifying Drive archive');
 let archive=await provider.open(onProgress);
 let town,hero,guardian;
 try{
 onProgress('Preparing Lanternreach geometry');
 let map=await archive.readModel('Act-I-Lanternreach-B08.json');
 town=efNativeActorVisual(THREE,map);map=null;
 onProgress(upgraded?'Preparing Nyxen R11':'Preparing Nyxen');
 let character;
 if(upgraded){archive=null;character=await provider.loadGuardianCharacter('character',onProgress);}
 else{character=await archive.readModel('Nyxen-R04-Waist-Flow-Main.json');archive=null;}
 hero=efNativeActorVisual(THREE,character,{nativeAvatarMaterial:upgraded});character=null;
 onProgress('Preparing Nyxen textures');
 const heroTextures=await hero.loadTextures(32*1024*1024);
 let guardianTextures=null;
 if(upgraded){
  onProgress('Preparing Aeloria R32');
  let dragon=await provider.loadGuardianCharacter('guardian',onProgress);
  guardian=efNativeActorVisual(THREE,dragon,{nativeAvatarMaterial:true});dragon=null;
  onProgress('Preparing Aeloria textures');
  guardianTextures=await guardian.loadTextures(24*1024*1024);
  if(!guardianTextures.loaded||guardianTextures.failed||!heroTextures.loaded||heroTextures.failed)throw Error('A required character texture could not be decoded');
 }
 onProgress('Preparing town textures');
 const townTextures=await town.loadTextures(96*1024*1024);
 if(heroTextures.failed||townTextures.failed)onProgress('Some textures could not be decoded; geometry retained');

 onProgress('Preparing authored collision');
 const collision=efBuildCollision(THREE,await loadCollision('1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl'));
 onProgress('Checking arrival spawn');
 const y=collision.floor(0,150);
 if(y===null||collision.blocked(0,y,150))throw Error('Arrival spawn is not walkable');
 hero.root.position.set(0,y,150);hero.root.rotation.y=Math.PI;
 const root=new THREE.Group();root.name='Lanternreach B08';root.add(town.root,hero.root);
 let heroIdle=null,heroRun=null,npcIdle=null,lastMotion='idle';
 if(upgraded){
  if(![efGuardianClips.hero.walk,efGuardianClips.hero.run,efGuardianClips.hero.sprint].every(k=>hero.clips[k]))throw Error('Nyxen approved locomotion clips missing');
  const location=efGuardianPlacement(collision);guardian.root.position.set(...location);
  guardian.root.rotation.y=Math.atan2(hero.root.position.x-location[0],hero.root.position.z-location[2]);
  root.add(guardian.root);
  heroRun=efGuardianIdle(hero,efGuardianClips.run);
  heroIdle=efGuardianIdle(hero,efGuardianClips.hero);
  npcIdle=efGuardianIdle(guardian,efGuardianClips.guardian);
 }
 function resetAnimations(){lastMotion='idle';if(upgraded){heroIdle.reset();npcIdle.reset();}else hero.resetAnimation('idle');}
 function update(dx,dz,dt){
 const p=hero.root.position,old=p.clone();
 town.root.updateWorldMatrix(true,false);
 const inverse=town.root.matrixWorld.clone().invert();
 const local=p.clone().applyMatrix4(inverse);
 const target=p.clone().add(new THREE.Vector3(dx,0,dz)).applyMatrix4(inverse);
 const next=guardian?efGuardianMove(collision,local,target.x-local.x,target.z-local.z,guardian.root.position.clone().applyMatrix4(inverse)):collision.move(local,target.x-local.x,target.z-local.z);
 p.copy(next.applyMatrix4(town.root.matrixWorld));
 const distance=Math.hypot(p.x-old.x,p.z-old.z),speed=dt>0?distance/dt:0;
 if(distance>1e-5){const targetYaw=Math.atan2(p.x-old.x,p.z-old.z),delta=targetYaw-hero.root.rotation.y,shortest=Math.atan2(Math.sin(delta),Math.cos(delta)),limit=4*Math.PI*Math.max(0,dt);hero.root.rotation.y+=Math.max(-limit,Math.min(limit,shortest));}
 if(upgraded){
  const motion=speed<.05?'idle':speed<3.5?'walk':speed<6.3?'run':'sprint';
  if(motion==='idle'){if(lastMotion!=='idle')heroIdle.reset();heroIdle.advance(dt);}
  else if(motion==='run'){if(lastMotion!=='run')heroRun.reset();heroRun.advance(dt);}
  else hero.animate(efGuardianClips.hero[motion],dt);
  lastMotion=motion;
  npcIdle.advance(dt);
 }else hero.animate(speed<.05?'idle':speed<3.5?'walk':speed<6.3?'run':'run_sprint',dt);
 return speed;
 }
 function inspect(){return {variant,hero:{position:hero.root.position.toArray(),rotation:hero.root.rotation.y,animation:hero.inspectAnimation(),meshParts:hero.root.children.filter(p=>p.isMesh).length},guardian:guardian?{position:guardian.root.position.toArray(),rotation:guardian.root.rotation.y,animation:guardian.inspectAnimation(),meshParts:guardian.root.children.filter(p=>p.isMesh).length,idle:npcIdle.inspect()}:null,collision:collision.inspect(),textureReport:{hero:heroTextures,town:townTextures,guardian:guardianTextures}};}
 return {variant,root,town,hero,guardian,collision,update,resetAnimations,inspect,worldFloor(x,z,y=hero.root.position.y){town.root.updateWorldMatrix(true,false);const local=new THREE.Vector3(x,y,z).applyMatrix4(town.root.matrixWorld.clone().invert());const floor=collision.floor(local.x,local.z,local.y);return floor===null?null:new THREE.Vector3(local.x,floor,local.z).applyMatrix4(town.root.matrixWorld).y;},textureReport:{hero:heroTextures,town:townTextures,guardian:guardianTextures},dispose(){guardian?.dispose();hero.dispose();town.dispose();root.removeFromParent();}};
 }catch(e){guardian?.dispose();hero?.dispose();town?.dispose();throw e;}
}

const efLanternreach={id:'emberfall-lanternreach',guardianId:'emberfall-lanternreach-guardian',prepared:null,busy:false};
const efLanternreachRefs=Object.freeze({
 schema:'swyrl-lanternreach-assets-v1',
 archive:'13oshYBaGPNeMAq1SGtEmdPA6nTwx9WXY',
 sha256:'bc0018a5689c99bf43da9ed3933cee34e1d973f3d315ae233122ccf2df96e4e3',
 town:'Act-I-Lanternreach-B08.json',
 character:'Nyxen-R04-Waist-Flow-Main.json',
 collision:'1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl'
});
const efLanternreachGuardianRefs=Object.freeze({...efLanternreachRefs,schema:'swyrl-lanternreach-assets-v2',character:'Nyxen-R11-Gameplay-24Clips.swyrl.json',characterHash:'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e',guardian:'Aeloria-Emberdrake-R32-Idle.swyrl.json',guardianHash:'4d2219d8564bdec708df3c606b8da717d501d69a2d72d8ff1d6cc8a0a424a531'});
function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema].includes(r.schema);}
function efLanternreachActorReference(actor){
 const prepared=efLanternreach.prepared,role=actor?.userData?.role,refs=prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs;
 if(role==='lanternreach-town'&&actor===prepared?.town.root)return {...refs,asset:'town'};
 if(role==='emberfall-player'&&actor===prepared?.hero.root)return {...refs,asset:'character'};
 if(role==='lanternreach-guardian'&&actor===prepared?.guardian?.root)return {...refs,asset:'guardian'};
 return null;
}
function efLanternreachValidateReference(ref){
 if(!efLanternreachOwnReference(ref))return false;
 const upgraded=ref.schema===efLanternreachGuardianRefs.schema,expected=upgraded?efLanternreachGuardianRefs:efLanternreachRefs;
 return (upgraded?['town','character','guardian']:['town','character']).includes(ref.asset)&&Object.entries(expected).every(([key,value])=>ref[key]===value);
}
function efLanternreachReferenceSet(records){
 const refs=records.filter(d=>efLanternreachOwnReference(d.nativeAsset));
 if(!refs.length)return null;
 const upgraded=refs[0].nativeAsset.schema===efLanternreachGuardianRefs.schema,expected=upgraded?['town','character','guardian']:['town','character'];
 if(refs.length!==expected.length||new Set(refs.map(d=>d.nativeAsset.asset)).size!==expected.length||!refs.every(d=>efLanternreachValidateReference(d.nativeAsset)&&d.nativeAsset.schema===refs[0].nativeAsset.schema))throw Error('Invalid Lanternreach saved asset references');
 if(upgraded){const roles={town:'lanternreach-town',character:'emberfall-player',guardian:'lanternreach-guardian'};if(!refs.every(d=>d.role===roles[d.nativeAsset.asset]))throw Error('Guardian project actor roles changed');}
 return upgraded?'guardian':'legacy';
}
async function efLanternreachPreload(records){
 const variant=efLanternreachReferenceSet(records);
 if(!variant)throw Error('Missing Lanternreach saved asset references');
 return efPrepareLanternreach(THREE,{variant,onProgress:p=>ef194Status(typeof p==='string'?p:'Restoring Lanternreach assets…')});
}
async function efLoadLanternreach(variant='legacy'){
 if(efLanternreach.busy||playing||simulating)return false;
 efLanternreach.busy=true;
 let prepared,stage='Starting Lanternreach';
 const report=p=>{if(typeof p==='string')stage=p;const detail=typeof p==='string'?p:p?.total?stage+' · '+Math.floor(100*p.loaded/p.total)+'%':stage;ef194Status(detail);};
 try{
 prepared=await efPrepareLanternreach(THREE,{variant,onProgress:report});
 report('Installing scene actors');
 if(playing||simulating)throw Error('Stop the active session before opening Lanternreach');
 clearAll();
 efLanternreach.prepared?.dispose();
 applyProjectMeta({name:variant==='guardian'?'Emberfall · Lanternreach — Dragon Guardian':'Emberfall · Lanternreach',template:efLanternreach.id,kind:ef194.kind,environment:'spatial-workspace',environmentSettings:{showTerrain:false,showScenery:false,fogNear:400,fogFar:1000},arpg:{schema:'emberfall-arpg-v1',zone:'Lanternreach',exploration:true,...(variant==='guardian'?{assetRevision:'guardian-r11-r32'}:{})}});
 const town=prepared.town.root,hero=prepared.hero.root;
 markActor(town,'group',{name:'Lanternreach B08',baked:true,folder:'Lanternreach/Environment',colliderRadius:0,role:'lanternreach-town'});
 markActor(hero,'hero',{name:variant==='guardian'?'Nyxen R11 · Player':'Nyxen · Player',team:'blue',baked:true,folder:'Lanternreach/Player',role:'emberfall-player',colliderRadius:prepared.collision.radius});
 if(prepared.guardian)markActor(prepared.guardian.root,'group',{name:'Aeloria R32 · Dragon Guardian',team:'neutral',baked:true,folder:'Lanternreach/NPCs',role:'lanternreach-guardian',colliderRadius:.9,components:[]});
 efLanternreach.prepared=prepared;
 applyEnvironmentSettings();clearGroup(waterGroup);
 setProjectBackground('#111b24');
 finishTemplate('hero');ef194FrameMap(false);initializeHistory();markSaved();
 // Direct starter construction bypasses the regular loadProject wrapper. Notify
 // the existing workspace controller before its post-load Game Engine transition
 // or an initially modeler-only session will overwrite this authored scene.
 window.SWYRL_ENGINE_WORKSPACES?.onNativeLoad?.(projectData());
 ef194Status('Lanternreach prepared · Play to explore');
 return true;
 }catch(e){prepared?.dispose();const message='Lanternreach failed at '+stage+': '+String(e?.message||e);ef194Status(message);console.error(message,e);alert(message);return false;}
 finally{efLanternreach.busy=false;}
}

function efInstallLanternreachSerialization(){
 if(efLanternreach.serializationInstalled)return;
 efLanternreach.serializationInstalled=true;
 const nativeActorData=actorData;
 actorData=function(actor){
  const data=nativeActorData(actor),ref=efLanternreachActorReference(actor);
  if(ref)data.nativeAsset=ref;
  return data;
 };
}

function efRestoreLanternreachActor(data,prepared){
 if(!efLanternreachValidateReference(data.nativeAsset))throw Error('Invalid Lanternreach asset reference');
 const actor=data.nativeAsset.asset==='town'?prepared.town.root:data.nativeAsset.asset==='character'?prepared.hero.root:prepared.guardian?.root;
 if(!actor)throw Error('Missing prepared Lanternreach actor');
 if(actor.parent===scene&&actors.includes(actor))return actor;
 markActor(actor,data.type,{name:data.name,baked:data.baked,team:data.team,role:data.role,folder:data.folder,tags:data.tags,components:data.components,colliderRadius:data.colliderRadius,manualVisible:data.manualVisible,editorLayerIds:data.editorLayerIds,groupParentId:data.groupParentId,groupChildIds:data.groupChildIds});
 actor.userData.id=data.id;
 actor.position.fromArray(data.position||[0,0,0]);
 actor.rotation.set(...(data.rotation||[0,0,0]));
 actor.scale.fromArray(data.scale||[1,1,1]);
 actor.userData.spawnPos=actor.position.toArray();
 syncActorVisibility(actor);
 return actor;
}

function efInstallLanternreachLifecycle(){
 efInstallLanternreachSerialization();
 if(efLanternreach.lifecycleInstalled)return;
 efLanternreach.lifecycleInstalled=true;
 const nativeFromData=fromData,nativeLoadProject=loadProject,nativeGhost=applyGhostVisual,nativeClearAll=clearAll;
 let restoring=0;
 clearAll=function(){const result=nativeClearAll();if(!restoring&&efLanternreach.prepared){efLanternreach.prepared.dispose();efLanternreach.prepared=null;}return result;};
 applyGhostVisual=function(actor){if(actor===efLanternreach.prepared?.town.root||actor===efLanternreach.prepared?.hero.root||actor===efLanternreach.prepared?.guardian?.root||actor.userData?.role==='lanternreach-town'||['emberfall-player','lanternreach-guardian'].includes(actor.userData?.role)&&actor.children.some(c=>c.isSkinnedMesh))return;return nativeGhost(actor);};
 fromData=function(data){
  if(!efLanternreachOwnReference(data?.nativeAsset))return nativeFromData(data);
  if(!efLanternreach.prepared)throw Error('Preload Lanternreach before restoring actors');
  return efRestoreLanternreachActor(data,efLanternreach.prepared);
 };
 loadProject=function(project,options={}){
  const records=project?.scene?.actors||[];
  const variant=efLanternreachReferenceSet(records);
  if(variant&&efLanternreach.prepared?.variant!==variant)throw Error('Use Lanternreach asynchronous project open before restoring this project');
  let result;restoring++;try{result=nativeLoadProject(project,options);}finally{restoring--;}
  if(variant){applyEnvironmentSettings();clearGroup(waterGroup);}
  if(!variant&&efLanternreach.prepared){efLanternreach.prepared.dispose();efLanternreach.prepared=null;}
  return result;
 };
 const nativeRestoreHistory=restoreHistory;
 restoreHistory=function(index){
  if(efLanternreach.busy||index<0||index>=history.length)return;
  const project=JSON.parse(history[index].snapshot);
  if(!project.scene?.actors?.some(d=>efLanternreachOwnReference(d.nativeAsset)))return nativeRestoreHistory(index);
  const entry=history[index],before=revision;
  return window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project,{preserveHistory:true,guard:()=>revision===before&&history[index]===entry}).then(()=>{
   historyIndex=index;revision++;markDirty();updateHistoryUI();editorLog('Restored: '+entry.label);
  }).catch(e=>toast('History restore failed: '+e.message));
 };
 const fileInput=document.getElementById('fileInput');
 if(fileInput){const previousHandler=fileInput.onchange;fileInput.onchange=async function(event){const file=this.files?.[0];if(!file)return;let project;try{project=JSON.parse(await file.text());}catch(e){return previousHandler?.call(this,event);}if(!project?.scene?.actors?.some(d=>efLanternreachOwnReference(d.nativeAsset)))return previousHandler?.call(this,event);try{await window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project);markSaved();toast('Lanternreach loaded.');}catch(e){alert(e.message);}finally{this.value='';}};}
 window.SWYRL_ENGINE_LANTERNREACH_PROJECT=Object.freeze({
  open:async(project,options={})=>{
   if(playing||simulating||efLanternreach.busy)throw Error('Stop the active session before opening Lanternreach');
   efLanternreach.busy=true;
   let prepared,previous=efLanternreach.prepared;
   let recovery, recoveryState, switched=false;
   try{
    recovery=projectData();recoveryState={history:structuredClone(history),historyIndex,revision,dirty};
    const before=revision, priorProject=currentProject;
    prepared=await efLanternreachPreload(project.scene.actors);
    if(playing||simulating||revision!==before||currentProject!==priorProject||options.guard&&!options.guard())throw Error('Workspace changed during asset loading');
    efLanternreach.prepared=prepared;
    switched=true;
    const result=loadProject(project,options);
    window.SWYRL_ENGINE_WORKSPACES?.onNativeLoad?.(project);
    previous?.dispose();
    return result;
   }catch(e){prepared?.dispose();efLanternreach.prepared=previous;if(switched){try{loadProject(recovery,{preserveHistory:true,workspaceLocal:true});history=recoveryState.history;historyIndex=recoveryState.historyIndex;revision=recoveryState.revision;updateHistoryUI();if(recoveryState.dirty)markDirty();else markSaved();}catch(rollback){throw Error(e.message+'; rollback failed: '+rollback.message);}}throw e;}
   finally{efLanternreach.busy=false;}
  }
 });
}

// Await this adapter at native local/account import boundaries; ordinary projects remain synchronous.
async function efLanternreachOpenProject(project,options={}){
 const refs=project?.scene?.actors?.some(d=>efLanternreachOwnReference(d.nativeAsset));
 if(efLanternreach.busy)throw Error('Lanternreach project transition in progress');
 if(refs)return window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project,options);
 return loadProject(project,options);
}
