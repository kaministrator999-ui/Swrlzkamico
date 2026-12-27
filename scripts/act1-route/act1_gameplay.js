/* ACT1 OPENING R01 — opt-in native route, scoped to the two new starter variants.
 * The older Lanternreach refs, project menus, B14/B17 runtime, and generic editor remain unchanged. */
const efAct1Index=id=>EF_ACT1_ROUTE.zones.findIndex(z=>z.id===id);
const efAct1Zone=id=>EF_ACT1_ROUTE.zones[efAct1Index(id)]||null;
const efAct1MobIds=new Set(EF_ACT1_ENCOUNTERS.zones.flatMap(z=>z.groups.flatMap(g=>g.members.map(m=>m.id))));
function efAct1Collision(THREE,doc,key){
 const base=EF_ACT1_ROUTE.maps[key];if(!base)return efBuildCollision(THREE,doc);
 const ground=base.floorIds,all=doc.parts.map(p=>p.id);if(ground.some(id=>!all.includes(id)))throw Error('Missing pinned Act I ground collider');
 return efBuildCollision(THREE,{...doc,gameplayLayout:{walkability:{schema:'swyrl-walkable-surfaces-v1',playerCapsule:[.9,1.9],maxStep:.205,parts:{ground,barriers:all.filter(id=>!ground.includes(id))}}}});
}
function efAct1FloorPoint(c,xy){
 const x=xy[0],z=xy.length===3?xy[2]:xy[1],y=c.floor(x,z,Infinity);if(y===null||c.blocked(x,y,z))throw Error('Act I anchor is not walkable');return new THREE.Vector3(x,y,z);
}
function efAct1Stats(raw={}){
 const num=(k,d,min,max)=>Number.isSafeInteger(raw[k])&&raw[k]>=min&&raw[k]<=max?raw[k]:d;
 const level=num('level',1,1,30),maxHp=115+(level-1)*14,maxMana=65+(level-1)*8,xpNeeded=num('xpNeeded',50,50,100000);
 return {level,maxHp,maxMana,xpNeeded,hp:num('hp',maxHp,0,maxHp),mana:num('mana',maxMana,0,maxMana),xp:num('xp',0,0,xpNeeded-1),gold:num('gold',0,0,100000),potions:num('potions',3,0,12),kills:num('kills',0,0,efAct1MobIds.size)};
}
function efAct1State(raw){
 const zone=efAct1Zone(raw?.zone)?.id||'sable-hollow';
 const validPos=Array.isArray(raw?.position)&&raw.position.length===3&&raw.position.every(n=>Number.isFinite(n)&&Math.abs(n)<1000);
 const defeats=Array.isArray(raw?.defeated)?[...new Set(raw.defeated.filter(id=>efAct1MobIds.has(id)))].slice(0,efAct1MobIds.size):[];
 let quests;const progression=validateProgressionSnapshot(EF_ACT1_LEARNING,raw?.progression??null);
 try{quests=makeHearthcrossQuestSystem(EF_ACT1_QUESTS,raw?.quests||null).snapshot();}catch(e){throw Error('Act I quest checkpoint invalid; no saved data replaced');}
 return {schema:'swyrl-act-i-progress-v1',routeRevision:EF_ACT1_ROUTE.registrySha256,zone,position:validPos?raw.position.slice():null,defeated:defeats,stats:efAct1Stats(raw?.stats),quests,progression,claimIds:Array.isArray(raw?.claimIds)?[...new Set(raw.claimIds.filter(x=>typeof x==='string'&&x.length<120))].slice(0,2):[]};
}
function efAct1ReadState(raw){
 if(raw!=null&&(raw.schema!=='swyrl-act-i-progress-v1'||raw.routeRevision!==EF_ACT1_ROUTE.registrySha256))throw Error('Unsupported Act I progress revision');
 return efAct1State(raw);
}
function efAct1ProfileKey(profile){return profile?.id&&/^ef-[a-z0-9-]{8,80}$/i.test(profile.id)&&['nyx','aeloria'].includes(profile.hero)?'swyrl.emberfall.act1-r01:'+profile.hero+':'+profile.id:null;}
function efAct1ReadProfile(profile){
 const key=efAct1ProfileKey(profile);if(!key)return null;const raw=localStorage.getItem(key);
 if(raw===null)return null;if(raw.length>64000)throw Error('Act I progress record too large');return efAct1ReadState(JSON.parse(raw));
}
function efAct1SaveData(s,state){
 const p=efAct1ReadState(state),key=efAct1ProfileKey(currentProject?.arpg?.characterProfile);
 if(key){const oldRaw=localStorage.getItem(key);if(oldRaw){const prior=efAct1ReadState(JSON.parse(oldRaw));if(prior.progression)assertProgressionMonotonic(EF_ACT1_LEARNING,prior.progression,p.progression);if(prior.defeated.some(id=>!p.defeated.includes(id))||prior.claimIds.some(id=>!p.claimIds.includes(id)))throw Error('Newer character progress exists; resume it from the character menu');}localStorage.setItem(key,JSON.stringify(p));} // atomic single-record write; do not mutate in-memory on failure.
 currentProject.arpg={...currentProject.arpg,act1Progress:p};
 s.act1.state=p;return p;
}
function efAct1Snapshot(s){
 const a=s.act1;return {...a.state,zone:s.lanternreach.zoneId,position:s.hero.position.toArray(),stats:efAct1Stats(s),quests:a.questSystem.snapshot(),progression:a.progression?.snapshot()||a.state.progression};
}
function efAct1Save(s){try{efAct1SaveData(s,efAct1Snapshot(s));return true;}catch(e){ef194Status('Could not save Act I progress: '+e.message);return false;}}
function efAct1Give(stats,xp,gold){
 const q={...stats,xp:stats.xp+xp,gold:stats.gold+gold};
 while(q.xp>=q.xpNeeded&&q.level<30){q.xp-=q.xpNeeded;q.level++;q.maxHp+=14;q.maxMana+=8;q.hp=Math.min(q.maxHp,q.hp+25);q.mana=q.maxMana;q.xpNeeded=Math.round(q.xpNeeded*1.35);}
 return q;
}
function efAct1RoofCutaway(THREE,doc,visual){
 const roofs=new Map(),walls=new Map(),baseByPart=new Map();
 for(const p of doc.parts){const g=p.group||'';if(/\s*\/\s*Roof$/i.test(g)){const base=g.replace(/\s*\/\s*Roof$/i,'');baseByPart.set(p.id,base);if(!roofs.has(base))roofs.set(base,[]);}}
 for(const o of visual.root.children){const id=o.userData?.nativePartId;if(!baseByPart.has(id))continue;roofs.get(baseByPart.get(id)).push(o);}
 for(const p of doc.parts){if(roofs.has(p.group)){if(!walls.has(p.group))walls.set(p.group,[]);const o=visual.root.children.find(x=>x.userData?.nativePartId===p.id);if(o){walls.get(p.group).push(o);baseByPart.set(p.id,p.group);}}}
 const all=[...roofs.values(),...walls.values()].flat(),ray=new THREE.Raycaster(),saved=new Map();let last=0;
 function fade(mesh){if(saved.has(mesh))return;const m=mesh.material;saved.set(mesh,{opacity:m.opacity,transparent:m.transparent,depthWrite:m.depthWrite});m.transparent=true;m.opacity=.13;m.depthWrite=false;m.needsUpdate=true;}
 function restore(mesh){const v=saved.get(mesh);if(!v)return;Object.assign(mesh.material,v);mesh.material.needsUpdate=true;saved.delete(mesh);}
 function update(p,c,npc=null){
  if(!all.length||!c||performance.now()-last<100)return;last=performance.now();const targets=[p.clone().add(new THREE.Vector3(0,1.12,0))];if(npc)targets.push(new THREE.Vector3(...npc.position).add(new THREE.Vector3(0,1.1,0)));
  const hits=new Set(),affected=new Set();for(const target of targets){const delta=target.clone().sub(c),length=delta.length();if(length<.5)continue;ray.set(c,delta.normalize());ray.near=.08;ray.far=length-.1;
   for(const h of ray.intersectObjects(all,false)){const building=baseByPart.get(h.object.userData.nativePartId);if(!building)continue;affected.add(building);hits.add(h.object);}
  }
  for(const b of affected)for(const roof of roofs.get(b)||[])hits.add(roof);
  for(const mesh of [...saved.keys()])if(!hits.has(mesh))restore(mesh);for(const mesh of hits)fade(mesh);
 }
 return {update,inspect:()=>({active:saved.size,roofGroups:roofs.size}),restore(){for(const o of [...saved.keys()])restore(o);}};
}
async function efAct1BuildMap(THREE,zone,onProgress){
 const provider=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;let visual,civic=[],collision,texture,layout,cutaway=null,groundDetail=null;
 try{
 if(zone.map==='lanternreach'){
  const doc=await provider.loadAct1CityVisual(onProgress);layout=doc.gameplayLayout;
  visual=efNativeActorVisual(THREE,doc,{mapQuality:true,arrivalTextureQuality:true,detailTextureUris:doc.materialRevision?.detailTextures,act1SculptNativeCanopyIds:EF_ACT1_NATIVE_CANOPIES,act1SceneryTextureBudget:true});
  texture=await visual.loadTextures(176*1024*1024);
  if(texture.failed||texture.loaded!==EF_ACT1_CITY_PIN.textureGroups)throw Error('Act I city texture validation failed');
  collision=efBuildCollision(THREE,await provider.loadCollision('1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl',onProgress,'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715'));
  if(layout.npcRoster?.schema!=='swyrl-lanternreach-npc-roster-v1'||JSON.stringify(layout.npcRoster.assets)!==JSON.stringify(efB17CivicPins))throw Error('Wrong B17 civic model pins');
  for(const [role,pin] of Object.entries(efB17CivicPins)){
   const override=EF_ACT1_CIVIC_OVERRIDES[role]||null;const actor=efNativeActorVisual(THREE,await (override?provider.loadAct1CivicNpc(role,onProgress):provider.loadCivicNpc(role,onProgress)),{nativeAvatarMaterial:true,menuMotion:true});
   try{const t=await actor.loadTextures(3*1024*1024);if(t.failed||!t.loaded)throw Error('NPC textures');actor.root.position.copy(efAct1FloorPoint(collision,pin.position));actor.root.rotation.y=pin.yaw;actor.root.name=pin.displayName;const idle=efGuardianIdle(actor,{main:'idle_main',variants:pin.clips.filter(k=>k!=='idle_main').map(clip=>({clip,weight:1}))});idle.reset();visual.root.add(actor.root);civic.push({role,pin,actor,idle});}catch(e){actor.dispose();throw e;}
  }
 }else{
  let doc=await provider.loadAct1Asset(zone.map,onProgress);layout=doc.gameplayLayout;
  visual=efNativeActorVisual(THREE,doc,{act1SceneryTextureBudget:true});cutaway=efAct1RoofCutaway(THREE,doc,visual);doc=null;
  texture=await visual.loadTextures(100*1024*1024);if(texture.failed||!texture.loaded)throw Error('Act I required zone texture decode failed: '+zone.id);if(EF_ACT1_DETAIL_IDS[zone.map]&&texture.estimatedBytes+1398102<=100*1024*1024){groundDetail=efAct1ApplyMetricGroundDetail(THREE,visual,zone.map);if(groundDetail)texture={...texture,estimatedBytes:texture.estimatedBytes+groundDetail.bytes,metricGroundDetail:groundDetail.partIds};}
  collision=efAct1Collision(THREE,await provider.loadAct1Asset(zone.map+'-collision',onProgress),zone.map);
  // Exact source bytes and native geometry validation are authoritative.
 }
 const lights=[];
 // Local warm fixtures from authored layout; limit real lights to 4 nearest, like the town.
 const authored=(layout?.artDirection?.lightPlacement||layout?.wardLights||[]).filter(x=>Array.isArray(x.position)&&x.position.length===3&&x.position.every(Number.isFinite));
 if(zone.map!=='lanternreach')for(let i=0;i<Math.min(4,authored.length);i++){const l=new THREE.PointLight(0xffb16d,12,7,2);visual.root.add(l);lights.push(l);}
 function lightUpdate(p){if(!lights.length)return;const close=[...authored].sort((a,b)=>Math.hypot(a.position[0]-p.x,a.position[2]-p.z)-Math.hypot(b.position[0]-p.x,b.position[2]-p.z));lights.forEach((l,i)=>{l.position.fromArray(close[i].position);l.visible=l.position.distanceTo(p)<18;});}
 return {visual,collision,texture,civic,layout,lightUpdate,cutaway,dispose(){cutaway?.restore();groundDetail?.dispose();for(const n of civic)n.actor.dispose();visual.dispose();}};
 }catch(e){groundDetail?.dispose();for(const n of civic)n.actor.dispose();visual?.dispose();throw e;}
}
async function efAct1Prepare(THREE,{variant,onProgress=()=>{},restore=null}={}){
 const starter=efStarterSpec(variant);if(starter?.map!=='act1')throw Error('Not an Act I starter');
 let state=efAct1ReadState(restore),zone=efAct1Zone(state.zone),map=null,hero=null,disposed=false;
 const provider=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;
 const stable=new THREE.Group();stable.name='Act I · streamed route';const root=new THREE.Group();root.name='Act I · opening route';
 let mapTicket=0,heroTextures=null,docs={};
 async function withEnemies(z){const m=await efAct1BuildMap(THREE,z,onProgress);try{m.mobs=await efAct1MapEnemies(THREE,m,z,docs,onProgress);const dispose=m.dispose;m.dispose=()=>{for(const e of m.mobs)e.visual.dispose();dispose();};return m;}catch(e){m.dispose();throw e;}}
 try{
 for(const id of Object.keys(EF_ACT1_ENCOUNTERS.archetypes))docs[id]=await provider.loadAct1Asset('mob:'+id,onProgress);
 map=await withEnemies(zone);
 hero=efNativeActorVisual(THREE,await provider.loadGuardianCharacter(starter.role,onProgress),{nativeAvatarMaterial:true,aeloriaMotion:starter.hero==='aeloria',menuMotion:true});
 heroTextures=await hero.loadTextures(32*1024*1024);if(heroTextures.failed||!heroTextures.loaded)throw Error('Starter hero texture failure');
 stable.add(map.visual.root);root.add(stable,hero.root);
 function validatedPosition(pos,fallback){if(pos)try{const p=efAct1FloorPoint(map.collision,pos);if(pos.length===2||Math.abs(p.y-pos[1])<.75)return p;}catch(_){}return efAct1FloorPoint(map.collision,fallback);}
 hero.root.position.copy(validatedPosition(state.position,zone.spawnForward));hero.root.rotation.y=Math.PI;
 const town={root:stable,updateGothicLights:p=>map?.lightUpdate(p),updateGateVisibility:(p,c)=>{map?.visual.updateGateVisibility?.(p,c);map?.cutaway?.update(p,c,ef194.session?.act1?.talk||null);}};
 const idleName=starter.hero==='nyx'?'idle_armed_main_r02':'idle_regal_main',walkName=starter.hero==='nyx'?'walk_armed_refined_r01':'walk_regal_staff',runName=starter.hero==='nyx'?'run_armed_refined_r02':'run_regal_staff';
 if(![idleName,walkName,runName].every(k=>hero.clips[k]))throw Error('Missing starter hero locomotion');
 function resetAnimations(){hero.resetAnimation(idleName,true);}
 function update(dx,dz,dt,attack=null){
  if(disposed)return 0;const p=hero.root.position,old=p.clone(),mag=Math.hypot(dx,dz),targetSpeed=starter.hero==='nyx'?2.8:2.7;
  const scale=mag>0?Math.min(1,targetSpeed*dt/mag):0;
  const circles=[...map.civic,...(map.mobs||[]).filter(e=>e.alive&&e.actor.visible).map(e=>({actor:{root:e.actor},pin:{radius:e.def.radius}})),...(zone.id==='hearthcross'?EF_ACT1_QUESTS.npcs.map(n=>({actor:{root:{position:new THREE.Vector3(...n.position)}},pin:{radius:.55}})):[])];
 const next=circles.length?efB17CivicMove(map.collision,p,dx*scale,dz*scale,circles):map.collision.move(p,dx*scale,dz*scale);
  // In the shared opening map, the watch gate is the logical safe-zone boundary. Never drag mobs across.
  p.copy(next);const speed=dt>0?Math.hypot(p.x-old.x,p.z-old.z)/dt:0;
  if(speed>.025){const yaw=Math.atan2(p.x-old.x,p.z-old.z),delta=yaw-hero.root.rotation.y;hero.root.rotation.y+=Math.max(-4*Math.PI*dt,Math.min(4*Math.PI*dt,Math.atan2(Math.sin(delta),Math.cos(delta))));}
  if(attack&&hero.clips[attack])hero.animate(attack,dt,dt);
  else if(speed<.025)hero.animate(idleName,dt,dt);
  else if(speed<1.3)hero.animate(walkName,dt*speed/(starter.hero==='nyx'?1.02:.7172),dt);
  else hero.animate(runName,dt*speed/(starter.hero==='nyx'?2.8:1.7571),dt);
  for(const n of map.civic){const q=n.actor.root.position;n.actor.root.visible=p.distanceTo(q)<38;if(n.actor.root.visible)n.idle.advance(dt);}
  map.lightUpdate(p);return speed;
 }
 async function changeZone(id,back=false,restorePos=null){
  const to=efAct1Zone(id);if(!to)throw Error('Unknown Act I zone');const ticket=++mapTicket;
  if(to.map===zone.map){zone=to;if(restorePos)hero.root.position.copy(validatedPosition(restorePos,back?to.spawnBack:to.spawnForward));return;}
  let pending;const prior=zone,priorPos=hero.root.position.clone();
  // A single resident area is essential on Quest. Release the prior render
  // resources before decoding the next exact map; retained checkpoint permits rollback.
  map?.dispose();map=null;await new Promise(r=>setTimeout(r,50));
  try{pending=await withEnemies(to);if(disposed||ticket!==mapTicket)throw Error('Act I map switch cancelled');
   let spawn;try{spawn=restorePos?efAct1FloorPoint(pending.collision,restorePos):null;if(spawn&&Math.abs(spawn.y-restorePos[1])>.75)spawn=null;}catch(_){}
   if(!spawn)spawn=efAct1FloorPoint(pending.collision,back?to.spawnBack:to.spawnForward);
   map=pending;pending=null;zone=to;stable.add(map.visual.root);hero.root.position.copy(spawn);hero.root.rotation.y=back?0:Math.PI;resetAnimations();
  }catch(e){pending?.dispose();if(!disposed&&ticket===mapTicket){try{const rollback=await withEnemies(prior);if(disposed||ticket!==mapTicket){rollback.dispose();throw Error('Act I restore cancelled');}map=rollback;zone=prior;stable.add(map.visual.root);hero.root.position.copy(priorPos);resetAnimations();}catch(recovery){throw Error(e.message+'; previous area unavailable, progress retained: '+recovery.message);}}throw e;}
 }
 resetAnimations();
 return {variant,root,town,hero,guardian:null,act1:true,get zoneId(){return zone.id},get zone(){return zone},get collision(){return map?.collision},get map(){return map},state,changeZone,update,resetAnimations,
 worldFloor(x,z,y=hero.root.position.y){return map?.collision.floor(x,z,y)??null;},
 inspect(){return {variant,act1:true,zone:zone.id,hero:{position:hero.root.position.toArray(),rotation:hero.root.rotation.y,animation:hero.inspectAnimation(),meshParts:hero.root.children.filter(p=>p.isMesh).length},collision:map?.collision.inspect()||null,textureReport:{hero:heroTextures,town:map?.texture||null},cutaway:map?.cutaway?.inspect()||null,civic:(map?.civic||[]).map(n=>({role:n.role,position:n.actor.root.position.toArray()}))};},
 cancel(){mapTicket++;},dispose(){disposed=true;mapTicket++;map?.dispose();hero?.dispose();root.removeFromParent();stable.removeFromParent();}}
 }catch(e){map?.dispose();hero?.dispose();throw e;}
}
function efAct1Members(zoneId){return (EF_ACT1_ENCOUNTERS.zones.find(z=>z.zoneId===zoneId)?.groups||[]).flatMap(g=>g.members);}
async function efAct1MapEnemies(THREE,map,zone,docs,onProgress){
 const sourceZone=zone.map==='ashwatch-rise'?'ashwatch-rise':zone.id;
 const members=efAct1Members(sourceZone);const mobs=[];
 try{for(const m of members){
  const def=EF_ACT1_ENCOUNTERS.archetypes[m.archetype],doc=docs[m.archetype];if(!def||!doc)throw Error('Unpinned starter mob '+m.id);
  const visual=efNativeActorVisual(THREE,doc,{nativeAvatarMaterial:true,menuMotion:true});try{
   const clip=def.clipNames;if(!Object.values(clip).every(k=>visual.clips[k]))throw Error('Incomplete starter enemy animation');
   const t=await visual.loadTextures(4*1024*1024);if(!t.loaded||t.failed)throw Error('Enemy texture missing');
   const pos=efAct1FloorPoint(map.collision,m.position);if(Math.abs(pos.y-m.position[1])>.075)throw Error('Starter enemy floor pin changed');
   visual.root.position.copy(pos);visual.root.rotation.y=m.yaw;visual.root.name=def.displayName;visual.resetAnimation(clip.idle,true);map.visual.root.add(visual.root);visual.root.visible=false;
   mobs.push({actor:visual.root,visual,id:m.id,def,spawn:pos.clone(),yaw:m.yaw,hp:def.maxHp,alive:true,aggro:false,attackAt:0,windup:null,deathTime:0,hitUntil:0,clip:clip.idle,zone:sourceZone,boss:false});
  }catch(e){visual.dispose();throw e;}
 }return mobs;}catch(e){for(const m of mobs)m.visual.dispose();throw e;}
}
function efAct1MobClip(e,clip,dt){if(e.clip!==clip){e.clip=clip;e.visual.resetAnimation(clip,true);}e.visual.animate(clip,dt,dt);}
function efAct1SyncMobs(s){
 const defeated=new Set(s.act1.state.defeated),safe=s.lanternreach.zone.safe;
 s.monsters=safe?[]:s.lanternreach.map.mobs||[];
 for(const e of s.lanternreach.map.mobs||[]){
  e.actor.position.copy(e.spawn);e.actor.rotation.y=e.yaw;e.hp=e.def.maxHp;e.alive=!defeated.has(e.id);e.aggro=false;e.windup=null;e.deathTime=0;e.hitUntil=0;e.attackAt=0;e.visual.resetAnimation(e.def.clipNames.idle,true);e.clip=e.def.clipNames.idle;e.actor.visible=!safe&&e.alive;
 }
 s.attackTarget=null;s.target=null;s.act1.attack=null;
}
function efAct1Sight(s,from,to){
 const c=s.lanternreach.collision,dist=Math.hypot(to.x-from.x,to.z-from.z),n=Math.max(1,Math.ceil(dist/.3));let y=from.y;
 for(let i=1;i<=n;i++){const t=i/n,x=from.x+(to.x-from.x)*t,z=from.z+(to.z-from.z)*t,f=c.floor(x,z,y);if(f===null||Math.abs(f-y)>.25||c.blocked(x,f,z))return false;y=f;}
 return true;
}
function efAct1QuestContext(s,anchor){
 const p=s.hero.position,loc=[...anchor.verifiedApproach],a=new THREE.Vector3(...loc),near=Math.hypot(p.x-a.x,p.z-a.z)<1.55;
 return {zone:s.lanternreach.zoneId,position:p.toArray(),lineOfSight:near&&efAct1Sight(s,p,a)};
}
function efAct1QuestApply(s,command,context){
 const a=s.act1,prev=a.questSystem.snapshot(),trial=makeHearthcrossQuestSystem(EF_ACT1_QUESTS,prev),result=trial.apply(command,context);
 if(!result.ok)return result;
 const snapshot=efAct1Snapshot(s);snapshot.quests=trial.snapshot();let stats={...snapshot.stats};
 for(const e of result.effects||[])if(e.type==='quest-reward'&&!snapshot.claimIds.includes(e.claimId)){stats=efAct1Give(stats,e.xp,e.gold);snapshot.claimIds.push(e.claimId);}
 const learning=efAct1LearningTrial(s);
 if(command.type==='talk'&&a.talk?.id)learning.apply({type:'talk',anchorId:a.talk.id},efAct1LearningContext(s,context));
 efAct1LearningLevel(s,learning,stats);snapshot.stats=stats;snapshot.progression=learning.snapshot();
 try{efAct1SaveData(s,snapshot);}catch(e){return {ok:false,reason:'Could not save quest progress; no reward claimed.'};}
 a.questSystem=trial;a.progression=learning;Object.assign(s,stats);efAct1LearningRefresh(s);return result;
}
function efAct1Kill(s,e,source=null){
 if(!e.alive)return false;const a=s.act1,trial=makeHearthcrossQuestSystem(EF_ACT1_QUESTS,a.questSystem.snapshot());
 const res=trial.apply({type:'defeat',mobId:e.id,zone:s.lanternreach.zoneId},{zone:s.lanternreach.zoneId,trusted:true});
 const snap=efAct1Snapshot(s);snap.quests=trial.snapshot();
 if(snap.defeated.includes(e.id))return false;
 const learning=efAct1LearningTrial(s),before=efAct1SkillData(s).unlocked,ctx=efAct1LearningContext(s);
 if(source)learning.apply(source,ctx);
 const event=learning.apply({type:'defeat',mobId:e.id},ctx);if(!event.ok){e.hp=1;return false;}
 snap.defeated.push(e.id);snap.stats=efAct1Give({...snap.stats,kills:snap.defeated.length},e.def.experience,e.def.gold);efAct1LearningLevel(s,learning,snap.stats);snap.progression=learning.snapshot();
 try{efAct1SaveData(s,snap);}catch(err){ef194Status('Progress could not be saved; retry attack.');e.hp=1;return false;}
 a.questSystem=trial;a.progression=learning;Object.assign(s,snap.stats);efAct1LearningRefresh(s);e.alive=false;e.hp=0;e.windup=null;e.deathTime=e.visual.clips[e.def.clipNames.death].duration||.75;
 efAct1MobClip(e,e.def.clipNames.death,0);ef194Vfx(e.actor.position,0xe8b08b,.18,.3);ef194Status(e.def.displayName+' defeated · +'+e.def.experience+' XP'+(!before&&efAct1SkillData(s).unlocked?' · '+efAct1SkillData(s).label+' unlocked!':''));return true;
}
function efAct1DamageEnemy(s,e,damage,source=null){
 if(!e?.alive||s.lanternreach.zone.safe)return false;
 if(e.act1Mark&&e.act1Mark.until>s.time&&source?.castId!==e.act1Mark.castId){damage+=e.act1Mark.bonus;efAct1CombatImpact(s,e.actor.position,e.act1Mark.color,1.25);e.act1Mark=null;}e.hp=Math.max(0,e.hp-damage);ef194Vfx(e.actor.position,0xffb973,.18,.22);
 if(e.hp===0)return efAct1Kill(s,e,source);if(source)efAct1ProgressionApply(s,source);
 e.aggro=true;e.hitUntil=s.time+.24;e.windup=null;e.attackAt=Math.max(e.attackAt,s.time+.28);efAct1MobClip(e,e.def.clipNames.hit,0);return true;
}
function efAct1Basic(s,e=null){
 if(!s?.act1||!s.lanternreach.map||s.dead||s.act1.loading||s.act1.talk||paused||s.lanternreach.zone.safe||s.cooldowns.slash>0||s.act1.classCast||s.act1.attack)return false;
 const staff=currentProject?.arpg?.playableHero==='aeloria',range=staff?3.8:2.15;
 const p=s.hero.position,v=e?.alive?e:ef194Nearest(range);
 if(!v||!v.alive||Math.hypot(p.x-v.actor.position.x,p.z-v.actor.position.z)>range||!efAct1Sight(s,p,v.actor.position))return false;
 const look=v.actor.position.clone().sub(p);s.hero.rotation.y=Math.atan2(look.x,look.z);s.look.copy(look).setY(0).normalize();
 const attackClip=staff?null:['attack_light_01','attack_light_02','attack_light_03'][s.act1.attackIndex++%3];
 const duration=attackClip?s.lanternreach.hero.clips[attackClip]?.duration||.55:.7;
 s.cooldowns.slash=Math.max(staff?.72:.52,duration*.8);
 s.act1.attack={target:v,staff,range,damage:staff?8:7,hitAt:s.time+(staff?.28:.22),endAt:s.time+Math.max(.42,duration),clip:attackClip,hit:false};
 if(attackClip)s.lanternreach.hero.resetAnimation(attackClip,true);
 return true;
}
function efAct1EnemyTick(s,e,dt){
 const def=e.def,p=e.actor.position,h=s.hero.position;
 if(!e.alive){if(e.deathTime>0){e.deathTime-=dt;efAct1MobClip(e,def.clipNames.death,dt);if(e.deathTime<=0)e.actor.visible=false;}return;}
 if(s.lanternreach.zone.safe||s.dead){e.windup=null;e.aggro=false;efAct1MobClip(e,def.clipNames.idle,dt);return;}
 const dist=Math.hypot(h.x-p.x,h.z-p.z),leash=Math.hypot(p.x-e.spawn.x,p.z-e.spawn.z),heroLeash=Math.hypot(h.x-e.spawn.x,h.z-e.spawn.z);
 if(leash>def.leashRadius||heroLeash>def.leashRadius+1){e.aggro=false;e.windup=null;}
 if(!e.aggro&&dist<=def.aggroRadius&&heroLeash<=def.leashRadius&&efAct1Sight(s,p,h))e.aggro=true;
 if(e.hitUntil>s.time){efAct1MobClip(e,def.clipNames.hit,dt);return;}
 if(e.windup){
  efAct1MobClip(e,def.clipNames.attack,dt);
  if(!e.windup.hit&&s.time>=e.windup.hitAt){e.windup.hit=true;if(dist<=def.attackRange+.25&&efAct1Sight(s,p,h)){s.hp=Math.max(0,s.hp-efAct1IncomingDamage(s,e,def.damage));ef194Vfx(h,0xc94e62,.16,.24);s.lastDamage=s.time;if(s.hp<=0){s.dead=true;s.quest='Fallen · Restart to return to the route';efAct1Save(s);}}}
  if(s.time>=e.windup.endAt)e.windup=null;return;
 }
 if(e.aggro&&dist<=def.attackRange&&s.time>=e.attackAt&&efAct1Sight(s,p,h)){
  e.actor.rotation.y=Math.atan2(h.x-p.x,h.z-p.z);
  e.windup={hitAt:s.time+def.attackWindup,endAt:s.time+(e.visual.clips[def.clipNames.attack]?.duration||.7),hit:false};e.attackAt=s.time+def.attackCooldown;e.visual.resetAnimation(def.clipNames.attack,true);e.clip=def.clipNames.attack;return;
 }
 const goal=e.aggro?h:e.spawn,dx=goal.x-p.x,dz=goal.z-p.z,d=Math.hypot(dx,dz);
 if(d>(e.aggro?def.attackRange*.8:.15)){
  const amount=Math.min(d,def.speed*dt*(e.act1SlowUntil>s.time?.55:1)),next=s.lanternreach.collision.move(p,dx/d*amount,dz/d*amount);
  if(s.lanternreach.zoneId==='ashwatch-rise'&&next.z<18.8){e.aggro=false;e.windup=null;return;}
  if(Math.hypot(next.x-e.spawn.x,next.z-e.spawn.z)<=def.leashRadius+.3&&Math.hypot(next.x-h.x,next.z-h.z)>(def.radius+.32)||!e.aggro){
   const moved=Math.hypot(next.x-p.x,next.z-p.z);if(moved>.0001){e.actor.rotation.y=Math.atan2(next.x-p.x,next.z-p.z);p.copy(next);efAct1MobClip(e,def.clipNames.walk,dt);return;}
  }
 }
 efAct1MobClip(e,def.clipNames.idle,dt);
}
function efAct1Nearby(s){
 if(!s.lanternreach.map)return null;
 const zone=s.lanternreach.zone,p=s.hero.position;
 const dist=a=>Math.hypot(p.x-a[0],p.z-a[2]);
 if(zone.id==='hearthcross'){
  const candidates=[...EF_ACT1_QUESTS.npcs,...EF_ACT1_QUESTS.interactionTargets].map(n=>({kind:'quest',target:n,d:dist(n.position)})).filter(x=>x.d<=2&&efAct1QuestContext(s,x.target).lineOfSight).sort((a,b)=>a.d-b.d);
  if(candidates.length)return candidates[0];
 }
 const i=efAct1Index(zone.id);
 if(zone.exit&&i<EF_ACT1_ROUTE.zones.length-1&&dist(zone.exit)<2.4)return {kind:'travel',id:EF_ACT1_ROUTE.zones[i+1].id,back:false,d:dist(zone.exit)};
 if(zone.entry&&i>0&&dist(zone.entry)<2.4)return {kind:'travel',id:EF_ACT1_ROUTE.zones[i-1].id,back:true,d:dist(zone.entry)};
 return efAct1LearningNearby(s);
}
async function efAct1Travel(s,id,back=false,logical=false){
 const a=s.act1;if(a.loading||a.talk||s.dead)return false;
 if(!logical){const near=efAct1Nearby(s);if(near?.kind!=='travel'||near.id!==id||near.back!==back)return false;}
 const from=s.lanternreach.zoneId;efAct1SkillClear(s);a.attack=null;a.loading=true;s.target=null;s.attackTarget=null;ef194.down.clear();ef194.resetStick?.();efAct1Hud(s);
 try{
  await s.lanternreach.changeZone(id,back,!logical&&efAct1Zone(id).map===s.lanternreach.zone.map?(back?efAct1Zone(id).spawnBack:efAct1Zone(id).spawnForward):null);
  if(ef194.session!==s)return false;
  a.state.zone=id;efAct1SyncMobs(s);efAct1ApplyAtmosphere(s);s.quest=s.lanternreach.zone.safe?'Safe haven · talk with the locals':'Explore '+s.lanternreach.zone.name;efAct1ProgressionApply(s,{type:'enter-zone',from,to:id});efAct1Save(s);ef194MoveCamera(true);ef194Status('Entering '+s.lanternreach.zone.name);return true;
 }catch(e){if(s.lanternreach.map)efAct1SyncMobs(s);ef194Status('Area unavailable: '+e.message);return false;}
 finally{a.loading=false;if(ef194.session===s){efAct1LearningRefresh(s);ef194RefreshHud(true);}}
}
function efAct1Interact(s){
 if(!s?.act1||s.dead||s.act1.loading)return false;
 if(s.act1.talk){s.act1.talk=null;efAct1Hud(s);return true;}
 const near=efAct1Nearby(s);if(!near)return false;
 if(near.kind==='travel'){void efAct1Travel(s,near.id,near.back);return true;}
 s.target=null;s.attackTarget=null;ef194.down.clear();efAct1SkillClear(s);s.act1.attack=null;s.act1.talk=near.target;efAct1Hud(s);return true;
}
function efAct1Hud(s){
 const hud=ef194.hud;if(!hud)return;
 let panel=hud.querySelector('#efAct1Panel');
 if(!s?.act1){panel?.remove();return;}
 const a=s.act1;
 if(!panel){
  panel=document.createElement('section');panel.id='efAct1Panel';panel.setAttribute('aria-label','Act I route and basic combat');
  panel.style.cssText='position:absolute;right:14px;bottom:16px;max-width:min(390px,62vw);z-index:16;pointer-events:auto;color:#f3e4c8;background:#10181eea;border:1px solid #ad9568;border-radius:9px;padding:9px 12px;display:flex;flex-direction:column;gap:6px;box-shadow:0 4px 18px #0009;font:14px system-ui';
  panel.innerHTML='<strong id="efAct1Area"></strong><small id="efAct1Progress"></small><div style="display:flex;gap:6px"><button id="efAct1Attack" type="button">Basic attack · Space</button><button id="efAct1Interact" type="button">Interact · E</button><button id="efAct1Potion" type="button">Potion</button><button id="efAct1Retry" type="button" hidden>Retry</button></div><div id="efAct1Learning"></div><select aria-label="Select class skill" id="efAct1SkillSelect" hidden></select><button id="efAct1Skill" hidden>Class skill · Q</button><small id="efAct1Mastery"></small><small id="efAct1Combo" style="color:#c8acdf"></small><small id="efAct1Offhand" style="color:#f4b96e"></small><div id="efAct1RankChoices"></div><div id="efAct1Talk" hidden></div>';
  hud.append(panel);panel.querySelector('#efAct1Skill').onclick=()=>efAct1CastSkill(s);panel.querySelector('#efAct1SkillSelect').onchange=event=>{efAct1SelectSkill(s,event.target.value);event.target.blur();};
  panel.querySelector('#efAct1Attack').onclick=()=>efAct1Basic(s);
  panel.querySelector('#efAct1Interact').onclick=()=>efAct1Interact(s);
  panel.querySelector('#efAct1Potion').onclick=()=>{if(ef194Potion())efAct1Save(s);};panel.querySelector('#efAct1Retry').onclick=()=>{stopSession();beginPlay();};
 }
 const area=panel.querySelector('#efAct1Area'),pr=panel.querySelector('#efAct1Progress'),attack=panel.querySelector('#efAct1Attack'),interact=panel.querySelector('#efAct1Interact'),talk=panel.querySelector('#efAct1Talk');
 area.textContent=s.lanternreach.zone.name+(s.lanternreach.zone.safe?' · Safe refuge':'');
 const objectives=a.questSystem.objectives();const active=objectives.filter(o=>o.status==='active'||o.status==='ready');
 pr.textContent=a.loading?'Preparing next area…':active.length?active.map(o=>o.title+': '+o.current+'/'+o.total).join(' · '):'Level '+s.level+' · '+s.kills+' foes cleared · '+s.gold+' gold';if(s.attackTarget?.alive)pr.textContent+=' · '+s.attackTarget.def.displayName+' '+s.attackTarget.hp+'/'+s.attackTarget.def.maxHp;
 const pot=panel.querySelector('#efAct1Potion'),retry=panel.querySelector('#efAct1Retry');pot.textContent='Potion ×'+s.potions;pot.disabled=!!(s.dead||a.loading||a.talk||s.hp>=s.maxHp||!s.potions);retry.hidden=!s.dead;attack.hidden=s.lanternreach.zone.safe;attack.disabled=!!(a.loading||a.talk||s.dead||s.cooldowns.slash>0);
 const k=efAct1SkillData(s),guide=efAct1LearningView(s,'desktop'),btn=panel.querySelector('#efAct1Skill'),rank=panel.querySelector('#efAct1RankChoices');
 panel.querySelector('#efAct1Learning').textContent=guide?.objective||'';
 btn.hidden=!k.unlocked||s.lanternreach.zone.safe;btn.disabled=!!(a.loading||a.talk||s.dead||efAct1Cooldown(s,k.id)>0||s.mana<k.cost||a.classCast||a.attack);
 btn.textContent=k.label+' · Q · '+k.cost+' mana'+(efAct1Cooldown(s,k.id)>0?' · '+efAct1Cooldown(s,k.id).toFixed(1)+'s':'');
 const sel=panel.querySelector('#efAct1SkillSelect'),catalog=s.act1.progression.catalog().filter(x=>x.unlocked),key=JSON.stringify(catalog.map(x=>[x.id,x.rank]));sel.hidden=!catalog.length;
 if(sel.dataset.key!==key){sel.replaceChildren(...catalog.map((x,i)=>{const o=document.createElement('option');o.value=x.id;o.textContent=(i+1)+' · '+x.label+' (Rank '+x.rank+')';return o;}));sel.dataset.key=key;}if(sel.value!==k.id)sel.value=k.id;
 panel.querySelector('#efAct1Mastery').textContent=k.unlocked?'Rank '+k.rank+' · Mastery '+k.masteryXP+(k.nextThreshold!=null?'/'+k.nextThreshold:'')+' · '+k.pointsAvailable+' skill points'+(k.extraEnabled?' · '+k.extra.replaceAll('-',' ')+' unlocked':''):'';
 const combo=panel.querySelector('#efAct1Combo');if(combo)combo.textContent=s.lanternreach.zone.safe?'':efAct1ComboHint(s,k);
 const stance=panel.querySelector('#efAct1Offhand');if(stance)stance.textContent=efAct1OffhandActive(s)?'Emberforged Edge · '+Math.max(0,s.act1.offhand.until-s.time).toFixed(1)+'s · '+(EF_ACT1_OFFHAND_FOLLOW[k.kind]?.mode||'weapon stance'):' ';
 const rankKey=JSON.stringify([k.id,k.rank,k.canUpgrade,k.awaitingTier,k.pointsAvailable]);if(rank.dataset.key!==rankKey){rank.dataset.key=rankKey;rank.replaceChildren();if(k.canUpgrade){const b=document.createElement('button');b.textContent='Advance to rank '+k.nextRank;b.onclick=()=>efAct1TryUpgrade(s);rank.append(b);}if(k.awaitingTier){for(const c of k.choices.find(t=>t.id===k.awaitingTier)?.choices||[]){const b=document.createElement('button');b.textContent=c.label||c.name||c.id;b.title=c.description||'';b.onclick=()=>efAct1TryAdvance(s,k.awaitingTier,c.id);rank.append(b);}}}
 const near=a.loading?null:efAct1Nearby(s);interact.disabled=!!a.loading||s.dead||!near&&!a.talk;
 interact.textContent=a.talk?'Close dialogue':near?.kind==='travel'?'Enter '+efAct1Zone(near.id).name+' · E':(near?.kind==='quest'||near?.kind==='learning')?(near.target.name?'Talk to '+near.target.name:'Inspect '+(near.target.label||'supplies'))+' · E':'Approach a gate or local';
 if(a.talk){
  const v=efAct1DialogueView(s);talk.hidden=false;
  const key=JSON.stringify(v);if(talk.dataset.key!==key){talk.dataset.key=key;talk.replaceChildren();const h=document.createElement('b'),p=document.createElement('p');h.textContent=v.speaker||a.talk.label;p.textContent=v.text||'';talk.append(h,p);
   for(const act of v.actions||[]){const b=document.createElement('button');b.type='button';b.textContent=act.label;b.style.marginRight='5px';b.onclick=()=>{const r=efAct1DialogueAction(s,act.command);if(!r.ok)ef194Status(r.reason);talk.dataset.key='';efAct1Hud(s);};talk.append(b);}
   const close=document.createElement('button');close.type='button';close.textContent='Leave';close.onclick=()=>{a.talk=null;efAct1Hud(s)};talk.append(close);}
 }else{talk.hidden=true;talk.dataset.key='';talk.replaceChildren();}
}
function efAct1InitSession(s){
 let state=efAct1ReadState(currentProject?.arpg?.act1Progress||s.lanternreach.state||null);
 if(state.zone!==s.lanternreach.zoneId)throw Error('Act I prepared zone mismatch');
 if(state.position){try{const p=efAct1FloorPoint(s.lanternreach.collision,state.position);if(Math.abs(p.y-state.position[1])<.75)s.hero.position.copy(p);}catch(_){}}
 Object.assign(s,state.stats);if(s.hp<=0)s.hp=s.maxHp;
 s.act1={state,questSystem:makeHearthcrossQuestSystem(EF_ACT1_QUESTS,state.quests),loading:false,talk:null,attack:null,attackIndex:0,lastSave:0};
 s.act1.progression=makeAct1Progression(EF_ACT1_LEARNING,state.progression,{hero:efAct1LearningHero(),zone:state.zone,defeated:state.defeated,level:s.level});s.act1.skillFx=[];s.act1.classCast=null;s.act1.manaTick=0;s.act1.movedAccum=0;s.act1.skillCooldowns={};try{const key=efAct1SelectedKey();if(key)s.act1.selectedSkill=localStorage.getItem(key);}catch(_){}
 s.pet.visible=false;s.quest=s.lanternreach.zone.safe?'Safe refuge · talk with locals':'Explore '+s.lanternreach.zone.name;
 efAct1SyncMobs(s);efAct1ApplyAtmosphere(s);efAct1LearningRefresh(s);efAct1Save(s);efAct1Hud(s);
}
function efAct1Update(s,dt){
 if(paused||ef638InventoryActive()||!s.act1)return;
 const a=s.act1;dt=Math.max(0,Math.min(.05,Number(dt)||0));s.time+=dt;for(const k of Object.keys(s.cooldowns))s.cooldowns[k]=Math.max(0,s.cooldowns[k]-dt);for(const id of Object.keys(a.skillCooldowns))a.skillCooldowns[id]=Math.max(0,a.skillCooldowns[id]-dt);
 if(!a.loading&&s.lanternreach.map&&!s.dead&&!a.talk&&!ef639VRModal(s)){
  const pos=s.hero.position;
  a.manaTick+=dt;if(a.manaTick>=.45){a.manaTick-=.45;s.mana=Math.min(s.maxMana,s.mana+1);}
  let dx=(ef194.down.has('d')||ef194.down.has('arrowright')?1:0)-(ef194.down.has('a')||ef194.down.has('arrowleft')?1:0),dz=(ef194.down.has('s')||ef194.down.has('arrowdown')?1:0)-(ef194.down.has('w')||ef194.down.has('arrowup')?1:0);
  const stick=ef194StickInput();if(stick){dx=stick.x;dz=stick.z;s.target=null;s.attackTarget=null;}
  if(!dx&&!dz&&s.target){dx=s.target.x-pos.x;dz=s.target.z-pos.z;if(Math.hypot(dx,dz)<.22){s.target=null;dx=dz=0;}}
  if(s.attackTarget?.alive){const t=s.attackTarget,range=currentProject.arpg.playableHero==='aeloria'?3.8:2.15;if(Math.hypot(pos.x-t.actor.position.x,pos.z-t.actor.position.z)<=range&&efAct1Sight(s,pos,t.actor.position)){s.target=null;dx=dz=0;efAct1Basic(s,t);}else{s.target=t.actor.position.clone();}}
  else s.attackTarget=null;
  const m=Math.hypot(dx,dz),att=a.attack;
  if(att&&s.time>=att.hitAt&&!att.hit){att.hit=true;if(att.target.alive&&Math.hypot(pos.x-att.target.actor.position.x,pos.z-att.target.actor.position.z)<=att.range&&efAct1Sight(s,pos,att.target.actor.position)){if(att.staff)ef194Vfx(att.target.actor.position,0x80b9d8,.32,.3);efAct1DamageEnemy(s,att.target,att.damage,{type:"basic-hit",mobId:att.target.id});}}
  if(att&&s.time>=att.endAt)a.attack=null;
  const stopForAttack=!!a.attack||!!a.classCast||!!a.dash;
  const speed=s.lanternreach.update(m>.001&&!stopForAttack?dx/m*Math.min(7*dt,stick?7*dt*Math.min(m,1):s.target?m:7*dt):0,m>.001&&!stopForAttack?dz/m*Math.min(7*dt,stick?7*dt*Math.min(m,1):s.target?m:7*dt):0,dt,a.classCast?.animationClip||a.classCast?.skill.clip||a.attack?.clip);
  efAct1AdvanceClassCast(s,dt);
  if(s.lanternreach.zoneId==='sable-hollow'&&!a.progression.snapshot().moved){a.movedAccum+=speed*dt;if(a.movedAccum>=1){efAct1ProgressionApply(s,{type:'move',distance:a.movedAccum});a.movedAccum=0;}}
  // Both regions share the authored opening mesh, but safe-town behavior changes at the gate.
  if(s.lanternreach.zoneId==='ashwatch-rise'&&pos.z<=17.7)void efAct1Travel(s,'hearthcross',false,true);
  else if(s.lanternreach.zoneId==='hearthcross'&&pos.z>=18.3)void efAct1Travel(s,'ashwatch-rise',true,true);
  if(!a.loading&&(s.hero.position.z>17.7||s.lanternreach.zoneId!=='ashwatch-rise'))for(const e of s.monsters)efAct1EnemyTick(s,e,dt);
 }else{if(a.classCast||a.skillFx.length||a.dash||a.ward||a.offhand)efAct1SkillClear(s);if(!a.loading&&s.lanternreach.map&&!s.dead)s.lanternreach.update(0,0,dt);}
 for(let i=s.vfx.length-1;i>=0;i--){const p=s.vfx[i];p.ttl-=dt;p.mesh.scale.setScalar(Math.max(.03,p.ttl/p.full));if(p.ttl<=0){ef194Dispose(p.mesh);s.vfx.splice(i,1);}}
 s.pet.visible=false;ef194MoveCamera();
 if(s.time-a.lastSave>4&&!a.loading&&!s.dead){a.lastSave=s.time;efAct1Save(s);}
 if(s.time-ef194.lastHud>.15){ef194.lastHud=s.time;ef194RefreshHud();}
}
function efAct1ApplyAtmosphere(s){
 const a=s.act1;
 if(!a.lightRestore){a.lightRestore={lights:scene.children.filter(o=>o.isHemisphereLight||o.isAmbientLight||o.isDirectionalLight).map(o=>({obj:o,intensity:o.intensity,color:o.color.clone(),ground:o.groundColor?.clone()})),fogNear:scene.fog.near,fogFar:scene.fog.far,fogColor:scene.fog.color.clone(),exposure:renderer.toneMappingExposure};}
 const safe=s.lanternreach.zone.safe;
 for(const {obj:o} of a.lightRestore.lights){if(o.isHemisphereLight){o.color.set(safe?0xc6d3df:0xb0c7de);o.groundColor.set(0x39443d);o.intensity=safe?1.25:1.08;}else if(o.isDirectionalLight){o.color.set(safe?0xffdeb0:0xc3d5ea);o.intensity=safe?1.05:.78;}else{o.intensity=.20;o.color.set(0xcbd4df);}}
 scene.fog.near=safe?40:27;scene.fog.far=safe?100:76;scene.fog.color.set(0x344451);renderer.toneMappingExposure=.92;
}
function efAct1RestoreAtmosphere(s){
 const a=s?.act1?.lightRestore;if(!a)return;
 for(const r of a.lights){r.obj.intensity=r.intensity;r.obj.color.copy(r.color);if(r.ground)r.obj.groundColor.copy(r.ground);}
 scene.fog.near=a.fogNear;scene.fog.far=a.fogFar;scene.fog.color.copy(a.fogColor);renderer.toneMappingExposure=a.exposure;s.act1.lightRestore=null;
}
