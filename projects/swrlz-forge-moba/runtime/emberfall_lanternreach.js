// Lanternreach preparation is transactional: no scene mutation until all assets validate.
async function efPrepareLanternreach(THREE,{loadCollision,onProgress=()=>{}}){
 const provider=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;
 loadCollision=loadCollision||provider?.loadCollision;
 if(!provider||typeof loadCollision!=='function')throw Error('Lanternreach asset providers unavailable');
 onProgress('Downloading and verifying Drive archive');
 const archive=await provider.open(onProgress);
 let town,hero;
 try{
 onProgress('Preparing Lanternreach geometry');
 const map=await archive.readModel('Act-I-Lanternreach-B08.json');
 town=efNativeActorVisual(THREE,map);
 onProgress('Preparing Nyxen');
 const character=await archive.readModel('Nyxen-R04-Waist-Flow-Main.json');
 hero=efNativeActorVisual(THREE,character);
 onProgress('Preparing Nyxen textures');
 const heroTextures=await hero.loadTextures(32*1024*1024);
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
 function update(dx,dz,dt){
 const p=hero.root.position,old=p.clone();
 town.root.updateWorldMatrix(true,false);
 const inverse=town.root.matrixWorld.clone().invert();
 const local=p.clone().applyMatrix4(inverse);
 const target=p.clone().add(new THREE.Vector3(dx,0,dz)).applyMatrix4(inverse);
 const next=collision.move(local,target.x-local.x,target.z-local.z);
 p.copy(next.applyMatrix4(town.root.matrixWorld));
 const distance=Math.hypot(p.x-old.x,p.z-old.z),speed=dt>0?distance/dt:0;
 if(distance>1e-5){const targetYaw=Math.atan2(p.x-old.x,p.z-old.z),delta=targetYaw-hero.root.rotation.y,shortest=Math.atan2(Math.sin(delta),Math.cos(delta)),limit=4*Math.PI*Math.max(0,dt);hero.root.rotation.y+=Math.max(-limit,Math.min(limit,shortest));}
 const clip=speed<.05?'idle':speed<3.5?'walk':speed<6.3?'run':'run_sprint';
 hero.animate(clip,dt);return speed;
 }
 return {root,town,hero,collision,update,worldFloor(x,z,y=hero.root.position.y){town.root.updateWorldMatrix(true,false);const local=new THREE.Vector3(x,y,z).applyMatrix4(town.root.matrixWorld.clone().invert());const floor=collision.floor(local.x,local.z,local.y);return floor===null?null:new THREE.Vector3(local.x,floor,local.z).applyMatrix4(town.root.matrixWorld).y;},textureReport:{hero:heroTextures,town:townTextures},dispose(){hero.dispose();town.dispose();root.removeFromParent();}};
 }catch(e){hero?.dispose();town?.dispose();throw e;}
}

const efLanternreach={id:'emberfall-lanternreach',prepared:null,busy:false};
const efLanternreachRefs=Object.freeze({
 schema:'swyrl-lanternreach-assets-v1',
 archive:'13oshYBaGPNeMAq1SGtEmdPA6nTwx9WXY',
 sha256:'bc0018a5689c99bf43da9ed3933cee34e1d973f3d315ae233122ccf2df96e4e3',
 town:'Act-I-Lanternreach-B08.json',
 character:'Nyxen-R04-Waist-Flow-Main.json',
 collision:'1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl'
});
function efLanternreachActorReference(actor){
 const role=actor?.userData?.role;
 if(role==='lanternreach-town'&&actor===efLanternreach.prepared?.town.root)return {...efLanternreachRefs,asset:'town'};
 if(role==='emberfall-player'&&actor===efLanternreach.prepared?.hero.root)return {...efLanternreachRefs,asset:'character'};
 return null;
}
function efLanternreachValidateReference(ref){
 return !!ref&&['town','character'].includes(ref.asset)&&Object.entries(efLanternreachRefs).every(([key,value])=>ref[key]===value);
}
async function efLanternreachPreload(records){
 const refs=records.filter(d=>d.nativeAsset?.schema===efLanternreachRefs.schema);
 if(refs.length!==2||!refs.every(d=>efLanternreachValidateReference(d.nativeAsset))||new Set(refs.map(d=>d.nativeAsset.asset)).size!==2)throw Error('Invalid Lanternreach saved asset references');
 return efPrepareLanternreach(THREE,{onProgress:p=>ef194Status(typeof p==='string'?p:'Restoring Lanternreach assets…')});
}

async function efLoadLanternreach(){
 if(efLanternreach.busy||playing||simulating)return false;
 efLanternreach.busy=true;
 let prepared,stage='Starting Lanternreach';
 const report=p=>{if(typeof p==='string')stage=p;const detail=typeof p==='string'?p:p?.total?stage+' · '+Math.floor(100*p.loaded/p.total)+'%':stage;ef194Status(detail);};
 try{
 prepared=await efPrepareLanternreach(THREE,{onProgress:report});
 report('Installing scene actors');
 if(playing||simulating)throw Error('Stop the active session before opening Lanternreach');
 clearAll();
 efLanternreach.prepared?.dispose();
 applyProjectMeta({name:'Emberfall · Lanternreach',template:efLanternreach.id,kind:ef194.kind,environment:'spatial-workspace',environmentSettings:{showTerrain:false,showScenery:false,fogNear:400,fogFar:1000},arpg:{schema:'emberfall-arpg-v1',zone:'Lanternreach',exploration:true}});
 const town=prepared.town.root,hero=prepared.hero.root;
 markActor(town,'group',{name:'Lanternreach B08',baked:true,folder:'Lanternreach/Environment',colliderRadius:0,role:'lanternreach-town'});
 markActor(hero,'hero',{name:'Nyxen · Player',team:'blue',baked:true,folder:'Lanternreach/Player',role:'emberfall-player',colliderRadius:prepared.collision.radius});
 efLanternreach.prepared=prepared;
 applyEnvironmentSettings();clearGroup(waterGroup);
 setProjectBackground('#111b24');
 finishTemplate('hero');ef194FrameMap(false);initializeHistory();markSaved();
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
 const actor=data.nativeAsset.asset==='town'?prepared.town.root:prepared.hero.root;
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
 applyGhostVisual=function(actor){if(actor===efLanternreach.prepared?.town.root||actor===efLanternreach.prepared?.hero.root||actor.userData?.role==='lanternreach-town'||actor.userData?.role==='emberfall-player'&&actor.children.some(c=>c.isSkinnedMesh))return;return nativeGhost(actor);};
 fromData=function(data){
  if(data?.nativeAsset?.schema!==efLanternreachRefs.schema)return nativeFromData(data);
  if(!efLanternreach.prepared)throw Error('Preload Lanternreach before restoring actors');
  return efRestoreLanternreachActor(data,efLanternreach.prepared);
 };
 loadProject=function(project,options={}){
  const records=project?.scene?.actors||[];
  const refs=records.filter(d=>d.nativeAsset?.schema===efLanternreachRefs.schema);
  if(refs.length){
   if(refs.length!==2||new Set(refs.map(d=>d.nativeAsset.asset)).size!==2||!refs.every(d=>efLanternreachValidateReference(d.nativeAsset)))throw Error('Invalid Lanternreach project references');
   if(!efLanternreach.prepared)throw Error('Use Lanternreach asynchronous project open before restoring this project');
  }
  let result;restoring++;try{result=nativeLoadProject(project,options);}finally{restoring--;}
  if(refs.length){applyEnvironmentSettings();clearGroup(waterGroup);}
  if(!refs.length&&efLanternreach.prepared){efLanternreach.prepared.dispose();efLanternreach.prepared=null;}
  return result;
 };
 const nativeRestoreHistory=restoreHistory;
 restoreHistory=function(index){
  if(efLanternreach.busy||index<0||index>=history.length)return;
  const project=JSON.parse(history[index].snapshot);
  if(!project.scene?.actors?.some(d=>d.nativeAsset?.schema===efLanternreachRefs.schema))return nativeRestoreHistory(index);
  const entry=history[index],before=revision;
  return window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project,{preserveHistory:true,guard:()=>revision===before&&history[index]===entry}).then(()=>{
   historyIndex=index;revision++;markDirty();updateHistoryUI();editorLog('Restored: '+entry.label);
  }).catch(e=>toast('History restore failed: '+e.message));
 };
 const fileInput=document.getElementById('fileInput');
 if(fileInput){const previousHandler=fileInput.onchange;fileInput.onchange=async function(event){const file=this.files?.[0];if(!file)return;let project;try{project=JSON.parse(await file.text());}catch(e){return previousHandler?.call(this,event);}if(!project?.scene?.actors?.some(d=>d.nativeAsset?.schema===efLanternreachRefs.schema))return previousHandler?.call(this,event);try{await window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project);markSaved();toast('Lanternreach loaded.');}catch(e){alert(e.message);}finally{this.value='';}};}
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
    previous?.dispose();
    return result;
   }catch(e){prepared?.dispose();efLanternreach.prepared=previous;if(switched){try{loadProject(recovery,{preserveHistory:true,workspaceLocal:true});history=recoveryState.history;historyIndex=recoveryState.historyIndex;revision=recoveryState.revision;updateHistoryUI();if(recoveryState.dirty)markDirty();else markSaved();}catch(rollback){throw Error(e.message+'; rollback failed: '+rollback.message);}}throw e;}
   finally{efLanternreach.busy=false;}
  }
 });
}

// Await this adapter at native local/account import boundaries; ordinary projects remain synchronous.
async function efLanternreachOpenProject(project,options={}){
 const refs=project?.scene?.actors?.some(d=>d.nativeAsset?.schema===efLanternreachRefs.schema);
 if(efLanternreach.busy)throw Error('Lanternreach project transition in progress');
 if(refs)return window.SWYRL_ENGINE_LANTERNREACH_PROJECT.open(project,options);
 return loadProject(project,options);
}
