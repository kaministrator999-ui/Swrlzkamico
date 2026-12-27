/* Act I original starter class skills. Gameplay-only, no external assets.
 * The progression journal owns unlock/rank/XP/points; the session owns the
 * animation, cost, cooldown, targeting, particles and transient projectiles. */
const EF_ACT1_CLASS_SKILLS=Object.freeze({"void-crescent":{"id":"void-crescent","hero":"nyx","label":"Void Crescent","clip":"skill_void_crescent_r01","duration":0.78,"release":0.25,"cost":12,"cooldown":3.2,"range":2.4,"radius":2.4,"damage":14,"color":10115069,"extra":"void-ripple","kind":"arc"},"twin-strike":{"id":"twin-strike","hero":"nyx","label":"Twin Strike","clip":"skill_twin_strike_r01","duration":0.7,"release":0.22,"cost":8,"cooldown":2.1,"range":2.3,"radius":2.3,"damage":9,"color":11434746,"extra":"third-echo","kind":"twin"},"shadowstep":{"id":"shadowstep","hero":"nyx","label":"Shadowstep","clip":"skill_shadowstep_r01","duration":0.55,"release":0.16,"cost":10,"cooldown":5.0,"range":3.3,"radius":0.5,"damage":0,"color":8937676,"extra":"shadow-reach","kind":"dash"},"veilguard":{"id":"veilguard","hero":"nyx","label":"Veilguard","clip":"skill_veilguard_r01","duration":0.72,"release":0.22,"cost":11,"cooldown":6.4,"range":0,"radius":1.1,"damage":0,"color":7624393,"extra":"veil-reinforce","kind":"ward","guard":12,"wardDuration":2.1},"dusk-fan":{"id":"dusk-fan","hero":"nyx","label":"Dusk Fan","clip":"skill_dusk_fan_r01","duration":0.76,"release":0.26,"cost":13,"cooldown":3.4,"range":5.7,"radius":0.32,"damage":9,"color":11632383,"extra":"dusk-spark","kind":"fan"},"nightbind":{"id":"nightbind","hero":"nyx","label":"Nightbind","clip":"skill_nightbind_r01","duration":0.88,"release":0.34,"cost":14,"cooldown":5.0,"range":4.2,"radius":1.8,"damage":9,"color":7821000,"extra":"binding-echo","kind":"bind"},"ember-whelp":{"id":"ember-whelp","hero":"aeloria","label":"Ember Whelp","clip":"skill_ember_whelp_r01","duration":0.9,"release":0.32,"cost":15,"cooldown":3.6,"range":6.3,"radius":0.9,"damage":16,"color":16746819,"extra":"ember-burst","kind":"dragon"},"cinder-lance":{"id":"cinder-lance","hero":"aeloria","label":"Cinder Lance","clip":"skill_cinder_lance_r01","duration":1.05,"release":0.38,"cost":11,"cooldown":2.8,"range":6.7,"radius":0.38,"damage":13,"color":16757838,"extra":"cinder-spark","kind":"lance"},"drakeward":{"id":"drakeward","hero":"aeloria","label":"Drakeward","clip":"skill_drakeward_r01","duration":1.0,"release":0.34,"cost":12,"cooldown":6.5,"range":0,"radius":1.15,"damage":0,"color":15903056,"extra":"drake-reinforce","kind":"ward","guard":17,"wardDuration":2.7},"ashen-step":{"id":"ashen-step","hero":"aeloria","label":"Ashen Step","clip":"skill_ashen_step_r01","duration":0.72,"release":0.22,"cost":10,"cooldown":5.5,"range":3.1,"radius":0.5,"damage":0,"color":13327671,"extra":"ashen-reach","kind":"dash"},"ember-ring":{"id":"ember-ring","hero":"aeloria","label":"Ember Ring","clip":"skill_ember_ring_r01","duration":1.1,"release":0.4,"cost":14,"cooldown":4.8,"range":2.8,"radius":2.8,"damage":12,"color":16745272,"extra":"ring-echo","kind":"ring"},"searing-mark":{"id":"searing-mark","hero":"aeloria","label":"Searing Mark","clip":"skill_searing_mark_r01","duration":0.86,"release":0.31,"cost":10,"cooldown":4.5,"range":5.5,"radius":0.65,"damage":7,"color":16751434,"extra":"mark-burst","kind":"mark"},"rebound-crescent":{"id":"rebound-crescent","hero":"nyx","label":"Rebound Crescent","clip":"skill_rebound_crescent_r01","duration":1.08,"release":0.34,"cost":16,"cooldown":4.7,"range":3,"radius":2.05,"damage":18,"color":10115069,"extra":"rebound-echo","kind":"rebound","sweepTheta":1.68},"emberforged-edge":{"id":"emberforged-edge","hero":"aeloria","label":"Emberforged Edge","clip":"skill_emberforged_invoke_r01","duration":0.92,"release":0.36,"cost":16,"cooldown":15,"range":5.2,"radius":1.85,"damage":7,"color":16749391,"extra":"emberforged-afterglow","kind":"offhand","stanceDuration":9},"gloam-requiem":{"id":"gloam-requiem","hero":"nyx","label":"Gloam Requiem","clip":"skill_gloam_requiem_r01","duration":1.32,"release":0.24,"cost":17,"cooldown":5.8,"range":2.35,"radius":2.05,"damage":17,"color":11240187,"extra":"gloam-fracture","kind":"requiem"},"drakeheart-verdict":{"id":"drakeheart-verdict","hero":"aeloria","label":"Drakeheart Verdict","clip":"skill_drakeheart_verdict_r01","duration":1.57,"release":0.29,"cost":19,"cooldown":6.4,"range":5.0,"radius":1.65,"damage":19,"color":16751434,"extra":"verdict-afterburn","kind":"verdict"}});
/* Chaining is earned by real combat evidence, never by a button press.
 * One setup per target (or one utility setup); one proc per follow-up cast.
 * These transient windows are deliberately not saved across zones or reloads. */
const EF_ACT1_COMBO_LINKS=Object.freeze({
 'void-crescent':['twin-strike','dusk-fan'],
 'twin-strike':['void-crescent','rebound-crescent'],
 'shadowstep':['twin-strike','rebound-crescent'],
 'veilguard':['void-crescent','nightbind'],
 'dusk-fan':['nightbind','rebound-crescent'],
 'nightbind':['dusk-fan','gloam-requiem'],
 'rebound-crescent':['nightbind','void-crescent'],
 'ember-whelp':['cinder-lance','ember-ring'],
 'cinder-lance':['searing-mark','ember-whelp'],
 'drakeward':['ember-ring','cinder-lance'],
 'ashen-step':['ember-ring','ember-whelp'],
 'ember-ring':['ember-whelp','searing-mark'],
 'searing-mark':['ember-whelp','drakeheart-verdict'],
 'emberforged-edge':['ember-ring','cinder-lance'],
 'gloam-requiem':['twin-strike','dusk-fan'],
 'drakeheart-verdict':['ember-whelp','cinder-lance']
});
function efAct1ComboStage(k){
 const choices=Array.isArray(k?.choices)?k.choices:[];
 return k?.rank>=7&&choices.some(x=>x.rank===7&&x.choiceId)?3:k?.rank>=4&&choices.some(x=>x.rank===4&&x.choiceId)?2:k?.rank>=3?1:0;
}
function efAct1ComboBook(s){
 const a=s.act1,b=a.comboBook;
 if(!b||b.zone!==s.lanternreach.zoneId)a.comboBook={zone:s.lanternreach.zoneId,targets:new Map(),utility:null,used:new Map()};
 const c=a.comboBook;for(const [id,t] of c.targets)if(t.until<=s.time)c.targets.delete(id);
 if(c.utility?.until<=s.time)c.utility=null;
 for(const [id,until] of c.used)if(until<=s.time)c.used.delete(id);
 return c;
}
function efAct1ComboPrepare(s,k,castId,target=null){
 if(!s?.act1||!k||!castId||!EF_ACT1_COMBO_LINKS[k.id]||s.dead||s.lanternreach.zone.safe)return;
 const c=efAct1ComboBook(s),t={id:k.id,castId,hero:k.hero,until:s.time+3.8,stage:efAct1ComboStage(k),time:s.time};
 if(target){if(!target.alive)return;const prior=c.targets.get(target.id);if(prior?.castId===castId)return;c.targets.set(target.id,t);}else{if(c.utility?.castId===castId)return;c.utility=t;}
}
function efAct1ComboCandidate(s,k,castId,target){
 if(!s?.act1||!castId||!target?.alive||s.dead||s.lanternreach.zone.safe)return null;
 const c=efAct1ComboBook(s);if(c.used.has(castId))return null;
 const valid=x=>x&&x.castId!==castId&&x.id!==k.id&&x.hero===k.hero&&EF_ACT1_COMBO_LINKS[x.id]?.includes(k.id)&&x.until>s.time;
 const mark=c.targets.get(target.id),utility=c.utility;
 // Actual mark consumption already supplies its existing damage; don't double it.
 const t=valid(mark)&&(mark.id!=='searing-mark'||target.act1Mark?.castId===mark.castId&&target.act1Mark.until>s.time)?mark:valid(utility)?utility:null;if(!t)return null;
 return {setup:t,kind:t===mark?'target':'utility',stage:Math.min(3,Math.max(t.stage,efAct1ComboStage(k))),bonus:t.id==='searing-mark'?0:Math.max(2,Math.round((k.damage||0)*(.18+.055*Math.max(t.stage,efAct1ComboStage(k)))))};
}
function efAct1ComboCommit(s,k,castId,target,combo){
 if(!combo)return;
 const c=efAct1ComboBook(s);if(c.used.has(castId))return;c.used.set(castId,s.time+12);
 if(combo.kind==='target'&&c.targets.get(target.id)===combo.setup)c.targets.delete(target.id);
 if(combo.kind==='utility'&&c.utility===combo.setup)c.utility=null;
 c.last={from:combo.setup.id,to:k.id,stage:combo.stage,until:s.time+2.4};
 efAct1ComboImpact(s,target.actor.position,k,combo.stage);
}
function efAct1ComboHint(s,k){
 if(!k?.unlocked)return '';
 const c=efAct1ComboBook(s),last=c.last;if(last?.until>s.time)return 'Chain: '+EF_ACT1_CLASS_SKILLS[last.from].label+' → '+EF_ACT1_CLASS_SKILLS[last.to].label;
 const current=[...c.targets.values(),c.utility].filter(t=>t?.until>s.time&&t.hero===k.hero).sort((a,b)=>b.time-a.time)[0];
 return current?'Chain ready: '+EF_ACT1_COMBO_LINKS[current.id].map(id=>EF_ACT1_CLASS_SKILLS[id].label).join(' / '):'Chain into '+(EF_ACT1_COMBO_LINKS[k.id]||[]).map(id=>EF_ACT1_CLASS_SKILLS[id].label).join(' / ');
}
function efAct1SkillData(s,id=null){
 const hero=currentProject?.arpg?.playableHero==='aeloria'?'aeloria':'nyx',first=hero==='nyx'?'void-crescent':'ember-whelp',chosen=EF_ACT1_CLASS_SKILLS[id||s?.act1?.selectedSkill||first],def=chosen?.hero===hero?chosen:EF_ACT1_CLASS_SKILLS[first];
 const info=s?.act1?.progression?.skill(def.id)||{id:def.id,label:def.label,unlocked:false,rank:1,masteryXP:0,modifiers:{},unlockedEffects:[]};
 const mod=info.modifiers||{},safe=(v,a,b,d=0)=>Number.isFinite(v)?Math.max(a,Math.min(b,v)):d;
 const extras=Array.isArray(info.unlockedEffects)?info.unlockedEffects.map(x=>typeof x==='string'?x:x?.id):[];
 return {...def,...info,id:def.id,label:def.label,clip:def.clip,duration:def.duration,release:def.release,hero:def.hero,
  damage:def.damage?Math.max(1,Math.round(def.damage+safe(mod.damageBonus,0,30))):0,
  stanceDuration:(def.stanceDuration||0)+safe(mod.durationBonus,0,3),guard:(def.guard||0)+safe(mod.guardBonus,0,40),wardDuration:(def.wardDuration||0)+safe(mod.durationBonus,0,3),
  range:def.range+safe(mod.rangeBonus,0,3),radius:def.radius+safe(mod.radiusBonus,0,3),
  cost:Math.max(1,Math.round(def.cost+safe(mod.costDelta,-8,8))),
  cooldown:Math.max(.9,def.cooldown*safe(mod.cooldownFactor,.55,1.4,1)),
  extraEnabled:extras.includes(def.extra)};
}
function efAct1RefreshClassSkills(s){
 const k=efAct1SkillData(s);s.classSkills=(s.act1.progression?.catalog()||[]).filter(x=>x.unlocked).map(x=>({id:x.id,label:x.label,unlocked:true}));s.skillPoints=Number(k.pointsAvailable)||0;
 if(!s.act1.selectedSkill||!s.classSkills.some(x=>x.id===s.act1.selectedSkill))s.act1.selectedSkill=s.classSkills[0]?.id||k.id;
}
function efAct1SelectedKey(){const p=currentProject?.arpg?.characterProfile;return p?.id?'swyrl.act1.selected-skill-r01:'+p.hero+':'+p.id:null;}
function efAct1SelectSkill(s,id){if(!s?.act1||!s.classSkills?.some(x=>x.id===id))return false;s.act1.selectedSkill=id;const key=efAct1SelectedKey();if(key)try{localStorage.setItem(key,id);}catch(_){}efAct1Hud(s);return true;}
function efAct1Cooldown(s,id){return Math.max(0,Number(s?.act1?.skillCooldowns?.[id])||0);}
function efAct1MobTarget(s,range,preferred=null){
 if(!s?.act1||!s.lanternreach.map)return null;const p=s.hero.position;
 const valid=e=>e?.alive&&s.monsters.includes(e)&&Math.hypot(e.actor.position.x-p.x,e.actor.position.z-p.z)<=range&&efAct1Sight(s,p,e.actor.position);
 if(valid(preferred))return preferred;
 return s.monsters.filter(valid).sort((a,b)=>a.actor.position.distanceToSquared(p)-b.actor.position.distanceToSquared(p)||a.id.localeCompare(b.id))[0]||null;
}
function efAct1CastSkill(s,id=null,enemy=null){
 if(!s?.act1||!s.lanternreach.map||s.dead||s.act1.loading||s.act1.talk||paused||ef639VRModal(s)||s.lanternreach.zone.safe||s.act1.attack||s.act1.classCast)return false;
 const k=efAct1SkillData(s,id);if(!k.unlocked||id&&id!==k.id||efAct1Cooldown(s,k.id)>0||!s.lanternreach.hero.clips[k.clip]){ef194Status(k.unlocked?'Class animation unavailable.':'Defeat a foe to awaken your first class skill.');return false;}
 if(k.kind==='offhand'&&efAct1OffhandActive(s)){ef194Status('Emberforged Edge is already active.');return false;}
 if(s.mana<k.cost){ef194Status('Not enough mana for '+k.label);return false;}
 const castId=s.act1.progression?.nextCastId(k.id);if(!castId)return false;
 const p=s.hero.position,enemyTarget=['ward','dash','ring','offhand'].includes(k.kind)?null:efAct1MobTarget(s,k.range,enemy),look=enemyTarget?enemyTarget.actor.position.clone().sub(p).setY(0):new THREE.Vector3(Math.sin(s.hero.rotation.y),0,Math.cos(s.hero.rotation.y));
 if(k.kind==='rebound'&&!enemyTarget){ef194Status('Rebound Crescent requires a nearby enemy.');return false;}if(look.lengthSq()<1e-7)look.set(0,0,-1);look.normalize();
 // Persist mana cost and accepted cast serial in the same progression record.
 // If the record cannot be saved, the effect, animation and cooldown never start.
 const accepted=efAct1ProgressionApply(s,{type:'skill-cast',skillId:k.id,castId},{},stats=>({...stats,mana:stats.mana-k.cost}));
 if(!accepted?.ok||!accepted.changed)return false;
 s.target=null;s.attackTarget=null;s.hero.rotation.y=Math.atan2(look.x,look.z);s.look.copy(look);s.act1.skillCooldowns[k.id]=k.cooldown;s.cooldowns.bolt=k.cooldown;
 s.act1.classCast={id:castId,skill:k,dir:look.clone(),targetId:enemyTarget?.id||null,zone:s.lanternreach.zoneId,start:s.time,releaseAt:s.time+k.release,endAt:s.time+k.duration,released:false,second:false,third:false,hostileNearby:!!efAct1MobTarget(s,6)};
 if(k.hero==='aeloria'&&['ring','dragon','lance','mark','verdict'].includes(k.kind)&&efAct1OffhandActive(s))s.act1.classCast.offhandSource=s.act1.offhand.cast.id;
 if(k.kind==='rebound'){const dist=Math.hypot(enemyTarget.actor.position.x-p.x,enemyTarget.actor.position.z-p.z);s.act1.classCast.rebound={forwardGoal:Math.min(2,Math.max(0,dist-1.02)),forwardPlanned:0,forwardActual:0,backPlanned:0,backActual:0,kickHit:false,swipe:false,echo:false,origin:p.toArray()};}s.lanternreach.hero.resetAnimation(k.clip,true);
 ef194Status(k.label+' · '+k.cost+' mana');return true;
}
function efAct1SkillFxAdd(s,mesh,life,tick,cosmetic=false){
 s.act1.skillFx=s.act1.skillFx||[];if(s.act1.skillFx.length>=8){if(cosmetic){ef194Dispose(mesh);return;}const i=s.act1.skillFx.findIndex(f=>f.cosmetic);const [prev]=s.act1.skillFx.splice(i<0?0:i,1);ef194Dispose(prev.mesh);}
 s.group.add(mesh);s.act1.skillFx.push({mesh,life,age:0,tick,cosmetic});
}
function efAct1SkillClear(s){if(!s?.act1)return;for(const f of s.act1.skillFx||[])ef194Dispose(f.mesh);s.act1.skillFx=[];s.act1.classCast=null;s.act1.dash=null;s.act1.ward=null;s.act1.comboBook=null;efAct1OffhandClear(s);}
function efAct1SkillFxTick(s,dt){
 const list=s.act1.skillFx||[];
 for(let i=list.length-1;i>=0;i--){const f=list[i];f.age+=dt;let active=true;try{active=f.tick?.(f,dt)!==false;}catch(e){console.warn('Act I skill effect cleanup',e);active=false;}
 if(!active||f.age>=f.life){const j=list.indexOf(f);if(j>=0){ef194Dispose(f.mesh);list.splice(j,1);}}}
}
function efAct1ColorPoints(T,count,color,radius,dir=0){
 const data=new Float32Array(count*3),geo=new T.BufferGeometry();geo.setAttribute('position',new T.BufferAttribute(data,3));
 const mat=new T.PointsMaterial({color,size:radius,transparent:true,opacity:.95,depthWrite:false,blending:T.AdditiveBlending,sizeAttenuation:true});
 const points=new T.Points(geo,mat);points.frustumCulled=false;points.userData.positions=data;return points;
}
function efAct1StaffTip(s){
 const bone=s.lanternreach.hero.root.getObjectByName('staff');if(bone?.isBone){bone.updateWorldMatrix(true,false);return bone.localToWorld(new THREE.Vector3(-.19372595,.61340210,.06457838));}
 return s.hero.position.clone().add(new THREE.Vector3(0,1.45,0));
}
function efAct1SkillStrike(s,enemy,k,castId,damage=k.damage){
 if(!enemy?.alive||!s.monsters.includes(enemy))return false;
 const combo=efAct1ComboCandidate(s,k,castId,enemy);
 const ok=efAct1DamageEnemy(s,enemy,damage+(combo?.bonus||0),{type:'skill-hit',skillId:k.id,castId,mobId:enemy.id});
 if(ok){efAct1ComboCommit(s,k,castId,enemy,combo);efAct1ComboPrepare(s,k,castId,enemy);}
 return ok;
}
function efAct1CrescentHit(s,cast){
 const k=cast.skill,p=s.hero.position;efAct1ArcVfx(s,cast);
 const hit=s.monsters.filter(e=>{if(!e.alive)return false;const v=e.actor.position.clone().sub(p).setY(0),d=v.length();return d>0&&d<=k.radius&&v.normalize().dot(cast.dir)>=Math.cos(1.20)&&efAct1Sight(s,p,e.actor.position)}).sort((a,b)=>a.actor.position.distanceToSquared(p)-b.actor.position.distanceToSquared(p)||a.id.localeCompare(b.id)).slice(0,3);
 for(const e of hit)efAct1SkillStrike(s,e,k,cast.id);
 if(k.extraEnabled){
  // Automatic rank milestone: one short delayed ripple, same cast ID (no
  // extra mastery XP), only enemies remaining in reach and line of sight.
  const T=THREE,o=new T.Group();o.name='Void mastery delay';o.position.copy(p);const origin=p.clone();let done=false;
  efAct1SkillFxAdd(s,o,.52,(f)=>{if(!done&&f.age>=.23){done=true;efAct1ArcVfx(s,cast,true);for(const e of hit){if(e.alive&&Math.hypot(e.actor.position.x-origin.x,e.actor.position.z-origin.z)<=k.radius*.72&&efAct1Sight(s,origin,e.actor.position))efAct1SkillStrike(s,e,k,cast.id,Math.max(2,Math.round(k.damage*.24)));}}});
 }
}
function efAct1EmberLaunch(s,cast){
 const T=THREE,k=cast.skill,mesh=efAct1EmberBody(T),trail=efAct1ColorPoints(T,22,0xff8135,.082);mesh.name='Ember Whelp · travelling dragon spark';mesh.position.copy(efAct1StaffTip(s));mesh.rotation.y=Math.atan2(cast.dir.x,cast.dir.z);mesh.add(trail);
 const start=mesh.position.clone(),ground=s.hero.position.clone(),target=s.monsters.find(e=>e.id===cast.targetId&&e.alive),dir=target?target.actor.position.clone().sub(start).setY(0):cast.dir.clone(),speed=9.5,total=Math.max(.8,k.range-Math.hypot(start.x-ground.x,start.z-ground.z)),life=total/speed+.12;if(dir.lengthSq()<1e-7)dir.copy(cast.dir);dir.normalize();mesh.rotation.y=Math.atan2(dir.x,dir.z);
 let travelled=0,groundPos=ground.clone(),previous=mesh.position.clone();const data=trail.userData.positions;
 efAct1SkillFxAdd(s,mesh,life,(f,dt)=>{
  if(s.lanternreach.zoneId!==cast.zone||s.lanternreach.zone.safe||s.dead)return false;
  const d=Math.min(total,travelled+speed*dt),x=start.x+dir.x*d,z=start.z+dir.z*d;
  const floor=s.lanternreach.worldFloor(x,z,groundPos.y);if(floor===null)return false;
  const nextGround=new T.Vector3(x,floor,z);if(!efAct1Sight(s,groundPos,nextGround)){efAct1EmberImpact(s,previous);return false;}
  // Travel slightly above floor, slewing down from the real staff tip.
  const y=T.MathUtils.lerp(start.y,floor+.82,Math.min(1,d/2.7));mesh.position.set(x,y,z);mesh.userData.firstVfxTick?.(f.age);
  // Segment collision in world x/z; only actual live mobs in current zone.
  let hit=null,first=Infinity;for(const e of s.monsters){if(!e.alive)continue;const p=e.actor.position,seg=mesh.position.clone().sub(previous).setY(0),len=seg.lengthSq();if(len<1e-9)continue;const t=T.MathUtils.clamp(new T.Vector3(p.x-previous.x,0,p.z-previous.z).dot(seg)/len,0,1),near=new T.Vector3(previous.x+seg.x*t,p.y,previous.z+seg.z*t);if(Math.hypot(p.x-near.x,p.z-near.z)<=e.def.radius+.28&&t<first&&efAct1Sight(s,groundPos,p)){hit=e;first=t;}}
  if(hit){efAct1SkillStrike(s,hit,k,cast.id);efAct1EmberImpact(s,mesh.position,k.extraEnabled);
   if(k.extraEnabled){for(const e of s.monsters.filter(e=>e.alive&&e!==hit&&Math.hypot(e.actor.position.x-hit.actor.position.x,e.actor.position.z-hit.actor.position.z)<=k.radius+1.1&&efAct1Sight(s,hit.actor.position,e.actor.position)).slice(0,2))efAct1SkillStrike(s,e,k,cast.id,Math.max(2,Math.round(k.damage*.35)));}
   return false;}
  for(let i=0;i<data.length/3;i++){const q=(i+1)/(data.length/3),a=i*2.39996+f.age*10;data[i*3]=Math.cos(a)*q*.18;data[i*3+1]=Math.sin(a)*q*.16;data[i*3+2]=-.20-q*1.2;}trail.geometry.attributes.position.needsUpdate=true;trail.material.opacity=1-.4*(d/total);
  travelled=d;previous.copy(mesh.position);groundPos.copy(nextGround);if(travelled>=total){efAct1EmberImpact(s,mesh.position);return false;}return true;
 });
}
function efAct1AdvanceClassCast(s,dt){
 const a=s.act1,cast=a.classCast;efAct1OffhandTick(s);if(cast?.skill.kind==='rebound')efAct1ReboundMovement(s,cast);if(cast&&!cast.released&&s.time>=cast.releaseAt){cast.released=true;efAct1ReleaseExpanded(s,cast);if(efAct1ComboStage(cast.skill)>0)efAct1MasteryAccent(s,cast);}
 if(cast?.skill.kind==='twin'&&!cast.second&&s.time>=cast.start+.41){cast.second=true;efAct1Twin(s,cast,true);}
 if(cast?.skill.kind==='twin'&&cast.skill.extraEnabled&&!cast.third&&s.time>=cast.start+.59){cast.third=true;efAct1Twin(s,cast,true,true);}
 if(cast?.skill.kind==='rebound'&&s.time>=cast.start+.66&&!cast.rebound.swipe){cast.rebound.swipe=true;efAct1ReboundSwipe(s,cast,false);}if(cast?.skill.kind==='rebound'&&cast.skill.extraEnabled&&s.time>=cast.start+.88&&!cast.rebound.echo){cast.rebound.echo=true;efAct1ReboundSwipe(s,cast,true);}if(cast&&['requiem','verdict'].includes(cast.skill.kind)&&cast.released)efAct1SequenceAdvance(s,cast);
 if(cast?.offhandPhase&&!cast.offhandPhase.released&&s.time>=cast.offhandPhase.releaseAt){cast.offhandPhase.released=true;efAct1OffhandRelease(s,cast);}if(cast&&s.time>=cast.endAt&&!efAct1OffhandBeginFollow(s,cast))a.classCast=null;
 efAct1DashTick(s,dt);if(a.ward&&a.ward.until<=s.time)a.ward=null;efAct1SkillFxTick(s,dt);
}

/* Original procedural first-class effects. No textures, external assets or gameplay changes.
 * All geometry/materials are children of the skill's transient group, cleaned by ef194Dispose.
 * +Z is forward; arc theta follows actual 1.20rad hit cone. */
function efAct1FirstFxMaterial(T,opacity=1,blend=T.AdditiveBlending){
 return new T.MeshBasicMaterial({vertexColors:true,transparent:opacity<1||blend===T.AdditiveBlending,opacity,depthWrite:false,side:T.DoubleSide,blending:blend,toneMapped:false});
}
function efAct1FirstFxMesh(T,pos,colors,idx,opacity=1,blend=T.AdditiveBlending){
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.setIndex(idx);g.computeBoundingSphere();
 return new T.Mesh(g,efAct1FirstFxMaterial(T,opacity,blend));
}
function efAct1ArcMesh(T,radius,theta=1.16,inner=.78,height=.88,color=0xc28bff,opacity=.88){
 // Real tapered cross-section: zero-energy edges, narrow hot edge, softer translucent violet interior.
 const n=42,cols=7,pos=[],idx=[],colors=[],base=new T.Color(color);
 for(let i=0;i<=n;i++){
  const u=i/n,a=(u*2-1)*theta,tip=Math.max(.005,Math.pow(Math.sin(Math.PI*u),.65)),rr=radius*(.69+.29*Math.sin(Math.PI*u)**.65);
  for(let j=0;j<cols;j++){
   const w=j/(cols-1),width=(1-inner)*radius*tip;
   const r=rr-width*(1-w),raise=.15*Math.sin(a)+.08*Math.sin(2*Math.PI*u)*tip;
   pos.push(Math.sin(a)*r,height+raise+(w-.5)*.022,Math.cos(a)*r);
   const energy=[0,.10,.28,.47,.92,.55,0][j]*tip;
   const c=base.clone().multiplyScalar(energy);colors.push(c.r,c.g,c.b);
  }
  if(i<n)for(let j=0;j<cols-1;j++){const q=i*cols+j;idx.push(q,q+1,q+cols,q+1,q+cols+1,q+cols);}
 }
 return efAct1FirstFxMesh(T,pos,colors,idx,opacity);
}
function efAct1FirstFxSparkCloud(T,count,color,width,seed=1){
 // A single geometry of tiny pointed streaks, rather than square sprites.
 const p=new Float32Array(count*12),c=[],idx=[],s=[];
 for(let i=0;i<count;i++){
  const x=Math.sin((i+1)*127.1+seed*3.3)*43758.5453,f=x-Math.floor(x),y=Math.sin((i+7)*78.233+seed*5.2)*10832.3,g=y-Math.floor(y);
  s.push({u:f,v:g,w:(i%7)/7});
  const cc=new T.Color(color);for(const t of [.10,.68,1,0])c.push(cc.r*t,cc.g*t,cc.b*t);
  const z=4*i;idx.push(z,z+1,z+2,z,z+2,z+3);
 }
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('color',new T.Float32BufferAttribute(c,3));g.setIndex(idx);
 const m=new T.Mesh(g,efAct1FirstFxMaterial(T,.9));m.frustumCulled=false;return {mesh:m,p,s,width};
}
function efAct1FirstFxSparkSet(o,i,x,y,z,dx,dz,dy,l,w){
 const p=o.p,k=i*12;const mag=Math.hypot(dx,dz)||1,ux=-dz/mag*w,uz=dx/mag*w;
 p[k]=x-dx*l;p[k+1]=y-dy*l;p[k+2]=z-dz*l;
 p[k+3]=x+ux;p[k+4]=y+w*.40;p[k+5]=z+uz;
 p[k+6]=x+dx*l*.45;p[k+7]=y+dy*l*.45;p[k+8]=z+dz*l*.45;
 p[k+9]=x-ux;p[k+10]=y-w*.40;p[k+11]=z-uz;
}
function efAct1ArcVfx(s,cast,ripple=false){
 const T=THREE,g=new T.Group(),r=cast.skill.radius*(ripple?.72:1),angleScale=(cast.skill.sweepTheta||1.20)/1.20;
 g.name=ripple?'Void ripple · mastery':'Void Crescent · paired blade wakes';g.position.copy(s.hero.position);g.rotation.y=Math.atan2(cast.dir.x,cast.dir.z);
 const layers=[];
 const layer=(rad,theta,inner,y,col,op,rot=0)=>{const q=efAct1ArcMesh(T,rad,theta*angleScale,inner,y,col,op);q.rotation.y=rot;g.add(q);layers.push({q,op,rot});};
 // Low, subtle ground air disturbance and two independent narrow elevated blade wakes.
 layer(r*.99,1.18,.87,.045,0x4c307c,.34);
 layer(r*.96,1.10,.81,.78,0x7440df,.68,-.055);
 layer(r,1.16,.93,.82,0xb583ff,.99,-.025);
 layer(r*.85,1.13,.84,1.08,0x5f49db,.63,.06);
 layer(r*.89,1.13,.945,1.12,0xe6c6ff,.96,.06);
 if(ripple)layer(r*.72,1.18,.82,.28,0x9d60ef,.65);
 const sparks=efAct1FirstFxSparkCloud(T,ripple?32:24,ripple?0xddb4ff:0xb69cff,.035,13);g.add(sparks.mesh);
 const light=new T.PointLight(0xaa78ff,ripple?3.8:2.7,3.0,2);light.position.set(0,.85,Math.min(1.8,r*.42));g.add(light);
 const update=f=>{
  const t=Math.min(1,f.age/f.life),fall=(1-t)**1.6,release=Math.min(1,.65+t*5);
  g.scale.set(1+t*.10,1,1+t*.10);
  for(let j=0;j<layers.length;j++){const x=layers[j];x.q.material.opacity=x.op*fall*release*(j===0?.8:1);x.q.rotation.y=x.rot+(j===1||j===2?-.10:.07)*t;}
  light.intensity=(ripple?3.8:2.7)*fall;
  for(let i=0;i<sparks.s.length;i++){const q=sparks.s[i],a=(q.u*2-1)*1.16*angleScale,rr=r*(.73+.20*q.v)+t*(.25+.65*q.w),y=.25+q.v*.9+t*(.35+.52*q.w)-t*t*.30;efAct1FirstFxSparkSet(sparks,i,Math.sin(a)*rr,y,Math.cos(a)*rr,Math.sin(a)*.50+Math.cos(a)*.60,Math.cos(a)*.5-Math.sin(a)*.6,.30,.14*(1-.55*t),sparks.width*(1-.7*t));}
  sparks.mesh.material.opacity=fall;sparks.mesh.geometry.attributes.position.needsUpdate=true;
 };
 update({age:0,life:ripple?.48:.43});
 efAct1SkillFxAdd(s,g,ripple?.48:.43,update);
}
function efAct1FirstFxColoredTube(T,points,radii,palette,ry=.9,n=9){
 const p=[],c=[],ix=[];const raw=points.map(x=>new T.Vector3(...x)),curve=new T.CatmullRomCurve3(raw,false,'centripetal');
 // Twice-sampled smooth centerline; original control points and taper remain explicit.
 const M=points.length,N=(M-1)*2+1,vs=[],radii2=[],palette2=[];
 for(let i=0;i<N;i++){const f=i/2,k=Math.min(M-2,Math.floor(f)),u=f-k;vs.push(curve.getPoint(i/(N-1)));radii2.push(T.MathUtils.lerp(radii[k],radii[k+1],u));palette2.push(new T.Color(palette[Math.min(k,palette.length-1)]).lerp(new T.Color(palette[Math.min(k+1,palette.length-1)]),u));}
 for(let j=0;j<N;j++){
  const a=vs[Math.max(0,j-1)],b=vs[Math.min(N-1,j+1)],d=b.clone().sub(a).normalize();
  const ref=Math.abs(d.y)>.9?new T.Vector3(0,0,1):new T.Vector3(0,1,0),side=new T.Vector3().crossVectors(ref,d).normalize(),up=new T.Vector3().crossVectors(d,side).normalize(),co=palette2[j];
  for(let i=0;i<n;i++){const th=i/n*Math.PI*2,r=radii2[j],q=vs[j].clone().addScaledVector(side,Math.cos(th)*r).addScaledVector(up,Math.sin(th)*r*ry);p.push(q.x,q.y,q.z);const lum=.57+.43*Math.max(0,Math.sin(th));c.push(co.r*lum,co.g*lum,co.b*lum);if(j<N-1){const k=j*n+i,l=j*n+(i+1)%n;ix.push(k,l,k+n,l,l+n,k+n);}}
 }
 for(let i=1;i<n-1;i++)ix.push(0,i+1,i,(N-1)*n,(N-1)*n+i,(N-1)*n+i+1);
 return {p,c,ix};
}
function efAct1FirstFxCombine(T,segments,opacity=1,blend=T.NormalBlending){
 const p=[],c=[],ix=[];for(const z of segments){const n=p.length/3;p.push(...z.p);c.push(...z.c);ix.push(...z.ix.map(i=>i+n));}
 return efAct1FirstFxMesh(T,p,c,ix,opacity,blend);
}
function efAct1FirstFxWings(T,side){
 const p0=[[0,.035,.19],[side*.13,.18,.12],[side*.30,.33,.055],[side*.56,.22,-.15],[side*.33,.095,-.12],[side*.42,.04,-.34],[side*.21,.045,-.24],[side*.23,-.04,-.42],[side*.08,-.02,-.25]];
 const p=p0.flat(),c=[],ix=[0,1,2,0,2,4,2,3,4,0,4,6,4,5,6,0,6,8,6,7,8];
 const colors=[0xffcf77,0xffcf91,0xffb433,0xde340b,0xfa6a17,0xff5417,0xfb711d,0xe23205,0xa52a05];
 for(const col of colors){let v=new T.Color(col);c.push(v.r,v.g,v.b)}
 // Mid-edge subdivision and a bowed center on each wing cell: coherent flexible membrane, no flat slab.
 const ps=p.slice(),cs=c.slice(),tris=[],edgeMap=new Map();
 const edge=(a,b)=>{const k=[Math.min(a,b),Math.max(a,b)].join(':'),found=edgeMap.get(k);if(found!==undefined)return found;const v=ps.length/3;for(let j=0;j<3;j++){ps.push((p[a*3+j]+p[b*3+j])*.5);cs.push((c[a*3+j]+c[b*3+j])*.5);}edgeMap.set(k,v);return v;};
 for(let i=0;i<ix.length;i+=3){const [a,b,e]=ix.slice(i,i+3),ab=edge(a,b),be=edge(b,e),ea=edge(e,a),mid=ps.length/3;for(let j=0;j<3;j++){ps.push((p[3*a+j]+p[3*b+j]+p[3*e+j])/3+(j===1?.034:0));cs.push((c[3*a+j]+c[3*b+j]+c[3*e+j])/3*.88);}const ring=[a,ab,b,be,e,ea];for(let j=0;j<6;j++)tris.push(mid,ring[j],ring[(j+1)%6]);}
 const group=new T.Group();group.add(efAct1FirstFxMesh(T,ps,cs,tris,.76,T.NormalBlending));
 const tubes=[];for(const path of [[0,1,2,3],[0,2,4,5],[0,4,6,7]])tubes.push(efAct1FirstFxColoredTube(T,path.map(i=>p0[i]),path.map((_,i)=>[.038,.028,.018,.003][i]),[0xffbf63,0xff9a30,0xf65c15,0xc82a04],.8,7));
 group.add(efAct1FirstFxCombine(T,tubes,.72,T.AdditiveBlending));return group;
}
function efAct1EmberBody(T){
 const g=new T.Group(),hot=0xffcc73,mid=0xe96b21,dark=0xb8320b;
 // Dragon anatomy is deliberately compact: neck rises to spear-shaped muzzle, paired horns,
 // membranous three-finger wings, tucked forelimbs, and a curling flame-tail.
 const tube=(p,r,col,ry=1,n=9)=>efAct1FirstFxColoredTube(T,p,r,col,ry,n);
 const core=[
  tube([[0,-.025,-.25],[0,-.01,-.14],[0,0,.02],[0,.015,.17],[0,.06,.24],[0,.13,.32],[0,.19,.41]],
   [.035,.075,.115,.125,.10,.075,.074],[dark,mid,0xffa344,mid,hot,hot,0xffb254],.8,10),
  tube([[0,.156,.29],[0,.20,.37],[0,.205,.47],[0,.165,.56],[0,.152,.65]],
   [.038,.107,.098,.061,.007],[0xff9a47,0xf48a2c,hot,0xffc06c,0xff9a45],.78,12),
  tube([[0,.13,.40],[0,.105,.49],[0,.115,.58],[0,.126,.64]],[.052,.049,.036,.004],[0xb64413,0xd95815,0xff9535,0xffb550],.5,9),
  tube([[0,-.015,-.18],[-.05,.005,-.37],[-.14,.065,-.53],[-.23,.10,-.71],[-.13,.20,-.85],[.045,.25,-.94],[.17,.22,-1.08]],
   [.062,.051,.041,.032,.023,.013,.002],[mid,0xfa751b,0xff9b2f,0xff6739,0xd8380b,0xfa5810,0xffad40],.85,8),
  tube([[0,.10,-.12],[0,.125,.045],[0,.15,.20],[0,.23,.32],[0,.27,.45]],
   [.016,.026,.028,.019,.005],[0xffaa32,hot,0xfff0bf,0xffd375,hot],.75,7)
 ];
 for(const side of [-1,1]){
  core.push(tube([[side*.065,.235,.37],[side*.10,.30,.29],[side*.13,.39,.21],[side*.11,.44,.16]],[.037,.027,.014,.003],[hot,0xffa443,0xff7232,0xf25912],.75,7));
  core.push(tube([[side*.085,-.035,.16],[side*.16,-.085,.08],[side*.14,-.135,-.06],[side*.12,-.125,-.135]],[.038,.028,.017,.003],[mid,0xffa03b,0xf67d20,0xffca60],.85,7));
  core.push(tube([[side*.08,-.03,-.10],[side*.14,-.06,-.21],[side*.11,-.095,-.32]],[.044,.025,.004],[mid,0xfa8530,hot],.85,7));
 }
 g.add(efAct1FirstFxCombine(T,core,.98,T.NormalBlending));
 const wings=[efAct1FirstFxWings(T,-1),efAct1FirstFxWings(T,1)];wings.forEach(w=>g.add(w));
 // Tiny hot eyes are not giant spherical blobs, and facial relief is readable in profile.
 const eyes=[];
 for(const side of [-1,1])eyes.push(tube([[side*.089,.213,.43],[side*.094,.23,.464],[side*.087,.225,.49]],[.006,.012,.004],[0xffd581,0xfff4c9,0xffd079],.55,6));
 g.add(efAct1FirstFxCombine(T,eyes,.95,T.AdditiveBlending));
 // Separate thin wisps, swept backwards and branching from body/tail. No opaque aura sphere.
 const flame=[];
 for(const side of [-1,1]){
  flame.push(tube([[side*.09,.07,.07],[side*.17,.11,-.20],[side*.25,.16,-.40],[side*.20,.23,-.64],[side*.36,.25,-.91]],[.035,.055,.047,.022,.001],[0xffc75b,0xd94608,0xb52708,0xa31d04,0x762203],.48,7));
  flame.push(tube([[side*.16,.19,.11],[side*.21,.31,-.08],[side*.30,.33,-.32],[side*.38,.37,-.54]],[.026,.041,.029,.001],[0xffbe49,0xff6b18,0xb52a02,0x601202],.40,6));
 }
 g.add(efAct1FirstFxCombine(T,flame,.58,T.AdditiveBlending));
 const light=new T.PointLight(0xff9538,2.2,2.5,2);light.position.set(0,.12,.18);g.add(light);
 g.scale.setScalar(1.38);
 // Optional existing projectile tick can animate wings using absolute effect age (stereo safe).
 g.userData.firstVfxTick=age=>{const flap=Math.sin(age*24)*.22;wings[0].rotation.z=flap;wings[1].rotation.z=-flap;light.intensity=2.2+.35*Math.sin(age*31);};
 return g;
}
function efAct1EmberImpact(s,point,strong=false){
 const T=THREE,g=new T.Group();g.name=strong?'Ember mastery · molten burst':'Ember Whelp · brief flame impact';g.position.copy(point);
 const sparks=efAct1FirstFxSparkCloud(T,strong?36:24,strong?0xffb854:0xff8a36,.045,27);g.add(sparks.mesh);
 // Tapered flames born at impact, not a persistent glowing sphere.
 const flames=[];
 for(let i=0;i<(strong?8:5);i++){const a=i*2.39996,r=.07+(i%3)*.08;const p=[[Math.sin(a)*r,-.10,Math.cos(a)*r],[Math.sin(a)*.18,.08,Math.cos(a)*.18],[Math.sin(a)*.25,.37+(i%3)*.09,Math.cos(a)*.25],[Math.sin(a)*.32,.66+(i%4)*.1,Math.cos(a)*.32]];flames.push(efAct1FirstFxColoredTube(T,p,[.035,.074,.045,.001],[0xffda83,0xff9f2b,0xf04b10,0x651806],.62,7));}
 const burst=efAct1FirstFxCombine(T,flames,.84,T.AdditiveBlending);g.add(burst);
 const light=new T.PointLight(0xff7a30,strong?5.5:3.1,strong?4:2.8,2);g.add(light);
 const update=f=>{const t=Math.min(1,f.age/f.life),fall=(1-t)**1.5,scale=strong?1.45:1;burst.scale.set(.68+t*1.25,.68+t*.88,.68+t*1.25);burst.material.opacity=.84*fall;sparks.mesh.material.opacity=fall;light.intensity=(strong?5.5:3.1)*fall;
 for(let i=0;i<sparks.s.length;i++){const q=sparks.s[i],a=i*2.39996,r=(.18+q.u)*t*scale,y=.1+q.v*.24+t*(.90+q.w*.55)-t*t*.66;efAct1FirstFxSparkSet(sparks,i,Math.cos(a)*r,y,Math.sin(a)*r,Math.cos(a)*.8,Math.sin(a)*.8,.5,.18*(1-.6*t),sparks.width*(1-.45*t));}
 sparks.mesh.geometry.attributes.position.needsUpdate=true;};
 update({age:0,life:strong?.55:.4});efAct1SkillFxAdd(s,g,strong?.55:.4,update);
}

/* Original additional starter effects. Native animation markers drive every release.
 * Collision-aware casts, bounded transient geometry, actual damage/movement/prevention
 * are the only source of mastery. No gear effects are fabricated. */
function efAct1NearbyHostiles(s,origin,radius){
 return s.monsters.filter(e=>e.alive&&Math.hypot(e.actor.position.x-origin.x,e.actor.position.z-origin.z)<=radius&&efAct1Sight(s,origin,e.actor.position)).sort((a,b)=>a.actor.position.distanceToSquared(origin)-b.actor.position.distanceToSquared(origin)||a.id.localeCompare(b.id));
}
function efAct1CombatImpact(s,p,color,strength=1){
 const T=THREE,g=new T.Group(),sparks=efAct1ColorPoints(T,14,color,.075),a=sparks.userData.positions;
 g.position.copy(p).add(new T.Vector3(0,.40,0));g.add(sparks);
 efAct1SkillFxAdd(s,g,.35,(f)=>{const u=f.age/f.life;for(let i=0;i<a.length/3;i++){const q=i*2.39996,r=(.12+.65*(i%5)/4)*u*strength;a[i*3]=Math.cos(q)*r;a[i*3+1]=.12+u*.7-u*u*.5;a[i*3+2]=Math.sin(q)*r;}sparks.geometry.attributes.position.needsUpdate=true;sparks.material.opacity=1-u;});
}
function efAct1RingMaterial(T,color,opacity){return new T.MeshBasicMaterial({color,transparent:true,opacity,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,toneMapped:false});}
function efAct1RuneRing(T,r,color,opaque=.7){
 const g=new T.Group(),geo=new T.RingGeometry(r*.85,r,64),m=new T.Mesh(geo,efAct1RingMaterial(T,color,opaque));m.rotation.x=-Math.PI/2;g.add(m);
 const border=new T.Mesh(new T.RingGeometry(r*.96,r*1.015,64),efAct1RingMaterial(T,color,.85));border.rotation.x=-Math.PI/2;border.position.y=.014;g.add(border);
 for(let i=0;i<8;i++){const a=i*Math.PI/4,shape=new T.Mesh(new T.PlaneGeometry(.065,r*.20),efAct1RingMaterial(T,color,.75));shape.rotation.set(-Math.PI/2,0,-a);shape.position.set(Math.sin(a)*r*.76,.02,Math.cos(a)*r*.76);g.add(shape);}
 return g;
}
function efAct1ComboAccent(s,p,k,stage,impact=false,dir=null){
 if((s.act1.skillFx||[]).length>=8)return;const T=THREE,g=new T.Group(),fire=k.hero==='aeloria',r=impact?.48:.62;
 const color=fire?0xf6a14d:0x9e76e4,bright=fire?0xffe0a0:0xe4c7ff;
 g.name=(impact?'Chain impact':'Mastery release')+' · '+k.label+' · '+stage;
 g.position.copy(p);g.position.y+=impact?.32:.04;
 const parts=[],add=(mesh,op)=>{g.add(mesh);parts.push({mesh,op});return mesh;};
 // Distinct heraldry: four ember-scale points, or two opposed crescent rows.
 const count=stage===0?2:stage===1?4:stage===2?6:8;
 for(let i=0;i<count;i++){
  const a=2*Math.PI*i/count,geometry=fire?new T.ConeGeometry(.09+.015*stage,.26+.045*stage,4):new T.RingGeometry(.13,.18,12,1,-.8,1.8);
  const shard=add(new T.Mesh(geometry,efAct1RingMaterial(T,i%2?bright:color,.8)),.8);
  shard.position.set(Math.sin(a)*r,.12+stage*.055,Math.cos(a)*r);shard.rotation.set(fire?.45:-Math.PI/2,a,a);
 }
 if(stage>=1){const rim=add(new T.Mesh(new T.RingGeometry(r*.88,r*.94,48),efAct1RingMaterial(T,color,.52)),.52);rim.rotation.x=-Math.PI/2;}
 if(stage>=2){const inner=add(new T.Mesh(new T.RingGeometry(r*.52,r*.56,32),efAct1RingMaterial(T,bright,.66)),.66);inner.rotation.x=-Math.PI/2;inner.position.y=.08;}
 if(dir)g.rotation.y=Math.atan2(dir.x,dir.z);
 efAct1SkillFxAdd(s,g,impact?.42:.52,(f)=>{const u=Math.min(1,f.age/f.life),fade=(1-u)**1.4;g.scale.setScalar(.72+u*.42);g.rotation.y+=(fire?1:-1)*.035;for(const {mesh,op} of parts)mesh.material.opacity=op*fade;},true);
}
function efAct1ComboImpact(s,p,k,stage){efAct1ComboAccent(s,p,k,stage,true);}
function efAct1MasteryAccent(s,cast){efAct1ComboAccent(s,s.hero.position,cast.skill,efAct1ComboStage(cast.skill),false,cast.dir);}
function efAct1TwistedBolt(T,k,kind){
 const g=new T.Group(),size=kind==='lance'?.38:.17;
 const core=new T.Mesh(new T.ConeGeometry(size,kind==='lance'?1.4:.72,9),efAct1RingMaterial(T,k.color,.96));core.rotation.x=Math.PI/2;core.position.z=.25;g.add(core);
 const rim=new T.Mesh(new T.ConeGeometry(size*.46,kind==='lance'?1.2:.53,7),efAct1RingMaterial(T,kind==='lance'?0xffedd1:0xe7d2ff,.96));rim.rotation.x=Math.PI/2;rim.position.z=.31;g.add(rim);
 const tail=new T.Mesh(new T.ConeGeometry(size*.72,kind==='lance'?1.8:.76,7),efAct1RingMaterial(T,k.color,.33));tail.rotation.x=-Math.PI/2;tail.position.z=-.48;g.add(tail);
 return g;
}
function efAct1ExpandedProjectile(s,cast,dir,origin,index){
 const T=THREE,k=cast.skill,g=k.kind==='offhand-bolt'?efAct1OffhandBlade(T,k,true):efAct1TwistedBolt(T,k,k.kind),speed=k.kind==='lance'?13:10.8,range=k.range;
 g.position.copy(origin);g.rotation.y=Math.atan2(dir.x,dir.z);
 const pts=efAct1ColorPoints(T,k.kind==='lance'?14:8,k.color,.085),data=pts.userData.positions;g.add(pts);
 let travel=0,prior=origin.clone(),height0=origin.y,ground=s.hero.position.clone();
 cast.hitIds=cast.hitIds||new Set();cast.totalHits=cast.totalHits||0;
 efAct1SkillFxAdd(s,g,range/speed+.16,(f,dt)=>{
  if(s.dead||s.lanternreach.zoneId!==cast.zone||s.lanternreach.zone.safe)return false;
  const d=Math.min(range,travel+dt*speed),x=origin.x+dir.x*d,z=origin.z+dir.z*d,y=s.lanternreach.worldFloor(x,z,ground.y);
  if(y===null||!efAct1Sight(s,ground,new T.Vector3(x,y,z)))return false;
  g.position.set(x,T.MathUtils.lerp(height0,y+.72,Math.min(1,d/2.3)),z);
  const seg=g.position.clone().sub(prior).setY(0),len=seg.lengthSq();let hits=[];
  if(len>1e-9)for(const e of s.monsters){if(!e.alive||cast.hitIds.has(e.id))continue;const p=e.actor.position,t=T.MathUtils.clamp(new T.Vector3(p.x-prior.x,0,p.z-prior.z).dot(seg)/len,0,1);if(Math.hypot(p.x-prior.x-seg.x*t,p.z-prior.z-seg.z*t)<=e.def.radius+.22&&efAct1Sight(s,ground,p))hits.push({e,t});}
  hits.sort((a,b)=>a.t-b.t);for(const {e} of hits){if(cast.totalHits>=(k.kind==='lance'?2:3))return false;cast.totalHits++;cast.hitIds.add(e.id);efAct1SkillStrike(s,e,k,cast.id);efAct1CombatImpact(s,e.actor.position,k.color);
   if(k.extraEnabled&&cast.totalHits===1){for(const other of efAct1NearbyHostiles(s,e.actor.position,1.05).filter(x=>x!==e&&!cast.hitIds.has(x.id)).slice(0,1)){cast.hitIds.add(other.id);efAct1SkillStrike(s,other,k,cast.id,Math.max(2,Math.round(k.damage*.26)));}efAct1CombatImpact(s,e.actor.position,k.color,1.5);}
   if(k.kind!=='lance'||cast.totalHits>=2)return false;
  }
  for(let i=0;i<data.length/3;i++){const a=i*2.39996+f.age*11,u=(i+1)/(data.length/3);data[3*i]=Math.cos(a)*u*.17;data[3*i+1]=Math.sin(a)*u*.14;data[3*i+2]=-.4-u*(k.kind==='lance'?1.45:.85);}pts.geometry.attributes.position.needsUpdate=true;pts.material.opacity=.95*(1-d/range*.35);
  travel=d;prior.copy(g.position);ground.set(x,y,z);return travel<range;
 });
}
function efAct1Twin(s,cast,second=false,echo=false){
 const k=cast.skill,center=s.hero.position.clone(),dir=cast.dir.clone(),visual={...cast,skill:{...k,radius:k.radius*(echo?.65:.83)},dir};
 if(second)visual.dir.applyAxisAngle(new THREE.Vector3(0,1,0),-.18);else visual.dir.applyAxisAngle(new THREE.Vector3(0,1,0),.18);
 efAct1ArcVfx(s,visual,echo);
 const t=efAct1NearbyHostiles(s,center,k.range).find(e=>e.actor.position.clone().sub(center).setY(0).normalize().dot(dir)>.36);
 if(t){efAct1SkillStrike(s,t,k,cast.id,echo?Math.max(2,Math.round(k.damage*.3)):k.damage);efAct1CombatImpact(s,t.actor.position,k.color,.85);}
}
function efAct1DashStart(s,cast){
 const k=cast.skill;const distance=k.range+(k.extraEnabled?.45:0);s.act1.dash={cast,origin:s.hero.position.clone(),remaining:distance,actual:0,speed:distance/.30};
 const T=THREE,g=new T.Group(),p=efAct1ColorPoints(T,24,k.color,.11),a=p.userData.positions;g.position.copy(s.hero.position);g.add(p);
 efAct1SkillFxAdd(s,g,.58,(f)=>{const u=f.age/f.life;for(let i=0;i<a.length/3;i++){const t=i/(a.length/3),h=.13+(i%6)*.16;a[i*3]=cast.dir.x*(t*Math.min(distance,s.act1.dash?.actual||distance))+.12*Math.sin(i*2.3);a[i*3+1]=h+u*.3;a[i*3+2]=cast.dir.z*(t*Math.min(distance,s.act1.dash?.actual||distance))+.12*Math.cos(i*2.3);}p.geometry.attributes.position.needsUpdate=true;p.material.opacity=.85*(1-u);});
}
function efAct1DashTick(s,dt){
 const d=s.act1.dash;if(!d)return;const p=s.hero.position,cast=d.cast;
 if(s.dead||s.lanternreach.zoneId!==cast.zone||s.lanternreach.zone.safe){s.act1.dash=null;return;}
 let amount=Math.min(d.remaining,d.speed*dt);const old=p.clone(),circles=s.monsters.filter(e=>e.alive).map(e=>({actor:{root:e.actor},pin:{radius:e.def.radius}}));
 const moved=efB17CivicMove(s.lanternreach.collision,p,cast.dir.x*amount,cast.dir.z*amount,circles);
 if(s.lanternreach.zoneId==='ashwatch-rise'&&moved.z<=18){s.act1.dash=null;return;}
 p.copy(moved);const dist=Math.hypot(p.x-old.x,p.z-old.z);d.actual+=dist;d.remaining-=amount;
 if(d.remaining<=.0001||dist<amount*.18){s.act1.dash=null;if(d.actual>=.8&&cast.hostileNearby){const evidence=efAct1ProgressionApply(s,{type:'skill-use',skillId:cast.skill.id,castId:cast.id,evidence:'distance',amount:d.actual},{hostileNearby:true});if(evidence?.ok)efAct1ComboPrepare(s,cast.skill,cast.id);}}
}
function efAct1WardStart(s,cast){
 const k=cast.skill,amount=k.guard+(k.extraEnabled?5:0);s.act1.ward={cast,remaining:amount,until:s.time+k.wardDuration};
 const T=THREE,g=new T.Group(),ring=efAct1RuneRing(T,1.05,k.color,.5);g.add(ring);
 // Eight thin scale-like translucent sectors: open center, clear hero visibility.
 for(let i=0;i<8;i++){const a=i*Math.PI/4,mesh=new T.Mesh(new T.SphereGeometry(1.02,8,4,a,.34,Math.PI*.27,Math.PI*.5),efAct1RingMaterial(T,k.color,.18));mesh.position.y=.82;mesh.scale.y=.78;g.add(mesh);}
 g.position.copy(s.hero.position);efAct1SkillFxAdd(s,g,k.wardDuration+.05,(f)=>{const w=s.act1.ward;if(!w||w.cast.id!==cast.id)return false;g.position.copy(s.hero.position);for(const m of g.children)if(m.material)m.material.opacity=.12+.15*w.remaining/amount;ring.rotation.y=f.age*.4;});
}
function efAct1IncomingDamage(s,enemy,damage){
 const ward=s.act1.ward;
 if(ward&&ward.until>s.time&&ward.remaining>0){const blocked=Math.min(damage,ward.remaining);ward.remaining-=blocked;damage-=blocked;efAct1CombatImpact(s,s.hero.position,ward.cast.skill.color,.8);const evidence=efAct1ProgressionApply(s,{type:'skill-use',skillId:ward.cast.skill.id,castId:ward.cast.id,evidence:'prevented',amount:blocked},{hostileNearby:true});if(evidence?.ok&&evidence.changed)efAct1ComboPrepare(s,ward.cast.skill,ward.cast.id);if(ward.remaining<=0)s.act1.ward=null;}
 return Math.max(0,damage);
}
function efAct1Wave(s,cast,origin,kind,echo=false){
 const T=THREE,k=cast.skill,r=k.radius*(echo?.65:1),mesh=efAct1RuneRing(T,r,k.color,kind==='bind'?.44:.7),hit=new Set();
 mesh.position.copy(origin);mesh.position.y+=.06;mesh.scale.setScalar(.11);
 efAct1SkillFxAdd(s,mesh,kind==='bind'?.72:.48,(f)=>{const u=Math.min(1,f.age/.30),rad=Math.max(.2,r*u);mesh.scale.setScalar(Math.max(.11,u));
 for(const e of efAct1NearbyHostiles(s,origin,rad)){if(hit.has(e.id)||hit.size>=4)continue;hit.add(e.id);const ok=efAct1SkillStrike(s,e,k,cast.id,echo?Math.max(2,Math.round(k.damage*.30)):k.damage);if(ok&&kind==='bind'&&e.alive)e.act1SlowUntil=Math.max(e.act1SlowUntil||0,s.time+2.6);}
 const opacity=Math.max(0,1-(f.age-.25)/Math.max(.1,f.life-.25));mesh.traverse(m=>{if(m.material)m.material.opacity=Math.min(.85,opacity*.8);});});
}
function efAct1Mark(s,cast){
 const k=cast.skill,t=efAct1MobTarget(s,k.range,s.monsters.find(e=>e.id===cast.targetId));
 if(!t)return;const ok=efAct1SkillStrike(s,t,k,cast.id);if(!ok)return;efAct1CombatImpact(s,t.actor.position,k.color,1.3);
 if(t.alive){t.act1Mark={castId:cast.id,until:s.time+4,bonus:Math.max(3,Math.round(k.damage*(k.extraEnabled?.85:.50))),color:k.color};
 const T=THREE,g=efAct1RuneRing(T,.7,k.color,.92);g.position.copy(t.actor.position).add(new T.Vector3(0,.06,0));efAct1SkillFxAdd(s,g,4,(f)=>{if(!t.alive||t.act1Mark?.castId!==cast.id||t.act1Mark.until<=s.time)return false;g.position.copy(t.actor.position);g.position.y+=.06;g.rotation.y=f.age*1.1;});}
}
function efAct1ReleaseExpanded(s,cast){
 const k=cast.skill;
 switch(k.kind){
  case 'arc':return efAct1CrescentHit(s,cast);
  case 'rebound':return efAct1ReboundKick(s,cast);
  case 'dragon':return efAct1EmberLaunch(s,cast);
  case 'twin':return efAct1Twin(s,cast);
  case 'dash':return efAct1DashStart(s,cast);
  case 'ward':return efAct1WardStart(s,cast);
  case 'offhand':return efAct1OffhandStart(s,cast);
  case 'requiem':case 'verdict':return efAct1SequenceRelease(s,cast,0);
  case 'fan':{const o=s.hero.position.clone().add(new THREE.Vector3(0,1.03,0));for(let i=0;i<3;i++)efAct1ExpandedProjectile(s,cast,cast.dir.clone().applyAxisAngle(new THREE.Vector3(0,1,0),(i-1)*.34),o.clone(),i);return;}
  case 'lance':return efAct1ExpandedProjectile(s,cast,cast.dir.clone(),efAct1StaffTip(s),0);
  case 'bind':{const t=efAct1MobTarget(s,k.range,s.monsters.find(e=>e.id===cast.targetId)),p=t?t.actor.position.clone():s.hero.position.clone().addScaledVector(cast.dir,2);const floor=s.lanternreach.worldFloor(p.x,p.z,p.y);if(floor===null||!efAct1Sight(s,s.hero.position,new THREE.Vector3(p.x,floor,p.z)))return;p.y=floor;efAct1Wave(s,cast,p,'bind');if(k.extraEnabled){const marker=new THREE.Group();efAct1SkillFxAdd(s,marker,.43,f=>{if(f.age>=.30&&!marker.userData.fired){marker.userData.fired=true;efAct1Wave(s,cast,p,'bind',true);}});}return;}
  case 'ring':{const p=s.hero.position.clone();efAct1Wave(s,cast,p,'ring');if(k.extraEnabled){const marker=new THREE.Group();efAct1SkillFxAdd(s,marker,.43,f=>{if(f.age>=.30&&!marker.userData.fired){marker.userData.fired=true;efAct1Wave(s,cast,p,'ring',true);}});}return;}
  case 'mark':return efAct1Mark(s,cast);
 }
}


/* Three distinct impact markers in one native cast. Actual targets are
 * recomputed at each phase, never inferred from a cosmetic particle or arc.
 * Phase 3 stays single-target even when the earlier stages are area attacks. */
const EF_ACT1_SEQUENCE_TIMES=Object.freeze({requiem:[.24,.57,.96],verdict:[.29,.69,1.12]});
function efAct1SequenceState(cast){return cast.sequence||(cast.sequence={released:[false,false,false],hitIds:new Set(),anchor:null});}
function efAct1SequenceAdvance(s,cast){
 const q=efAct1SequenceState(cast),times=EF_ACT1_SEQUENCE_TIMES[cast.skill.kind];if(!times||cast.offhandPhase)return;
 for(let phase=1;phase<3;phase++)if(!q.released[phase]&&s.time>=cast.start+times[phase])efAct1SequenceRelease(s,cast,phase);
}
function efAct1SequenceArc(s,p,dir,k,r,theta,phase){
 const T=THREE,g=new T.Group(),mesh=efAct1ArcMesh(T,r,theta,.83,phase===0?.9:.66,phase===0?0xd5a4ff:0x8b60e8,.9);
 g.name=phase===0?'Gloam Requiem · high left arc':'Gloam Requiem · low right arc';g.position.copy(p);g.rotation.y=Math.atan2(dir.x,dir.z);g.add(mesh);
 const edge=efAct1ArcMesh(T,r*.98,theta,.95,phase===0?.94:.70,0xe9ceff,.8);g.add(edge);
 efAct1SkillFxAdd(s,g,.34,f=>{const fade=Math.max(0,1-f.age/f.life);mesh.material.opacity=.9*fade;edge.material.opacity=.85*fade;},true);
}
function efAct1SequenceSeal(s,p,k,r,phase){
 const T=THREE,g=efAct1RuneRing(T,r,k.color,phase===1?.64:.85);g.name=phase===0?'Drakeheart · targeted seal':phase===1?'Drakeheart · expanding ignition':'Drakeheart · verdict impact';g.position.copy(p);g.position.y+=.06;
 efAct1SkillFxAdd(s,g,phase===1?.48:.38,f=>{const u=f.age/f.life;g.scale.setScalar(phase===1?1:.82+.18*u);g.traverse(m=>{if(m.material)m.material.opacity=.8*(1-u);});},true);
}
function efAct1SequenceThread(s,origins,target,k){
 const T=THREE,g=new T.Group(),end=target.clone().add(new T.Vector3(0,.48,0));
 g.name=k.hero==='nyx'?'Requiem · focused twin strike':'Drakeheart · focused flame verdict';
 for(const start of origins){const dir=end.clone().sub(start),length=dir.length();if(length<.015)continue;
  for(const [rad,col,op] of [[.034,k.color,.58],[.011,k.hero==='nyx'?0xf0d7ff:0xffe4a8,.9]]){
   const beam=new T.Mesh(new T.CylinderGeometry(rad*.38,rad,length,7),efAct1RingMaterial(T,col,op));beam.position.copy(start).addScaledVector(dir,.5);beam.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),dir.clone().normalize());g.add(beam);
  }
 }
 if(g.children.length)efAct1SkillFxAdd(s,g,.27,f=>g.traverse(m=>{if(m.material)m.material.opacity=.85*(1-f.age/f.life);}),true);
}
function efAct1SequenceRelease(s,cast,phase){
 const k=cast.skill,q=efAct1SequenceState(cast),hero=s.hero.position;if(q.released[phase]||s.dead||s.lanternreach.zone.safe||cast.zone!==s.lanternreach.zoneId)return false;
 q.released[phase]=true;
 const hit=(e,damage)=>{const ok=efAct1SkillStrike(s,e,k,cast.id,Math.max(1,Math.round(damage)));if(ok)q.hitIds.add(e.id);return ok;};
 const preferred=()=>s.monsters.find(e=>e.id===cast.targetId&&e.alive);
 if(k.kind==='requiem'&&phase<2){
  const dir=cast.dir.clone().applyAxisAngle(new THREE.Vector3(0,1,0),phase===0?.24:-.24),radius=k.radius*(phase===0?1:.94),theta=phase===0?1.04:1.12;
  efAct1SequenceArc(s,hero,dir,k,radius,theta,phase);
  const targets=efAct1NearbyHostiles(s,hero,radius).filter(e=>{const d=e.actor.position.clone().sub(hero).setY(0);return d.lengthSq()>1e-8&&d.normalize().dot(dir)>=Math.cos(theta);}).slice(0,3);
  for(const e of targets)hit(e,k.damage*.235);return targets.length>0;
 }
 if(k.kind==='verdict'&&phase===0){
  const t=efAct1MobTarget(s,k.range,preferred());if(!t)return false;const p=t.actor.position.clone();q.anchor=p;cast.targetId=t.id;efAct1SequenceSeal(s,p,k,.55,0);return hit(t,k.damage*.26);
 }
 if(k.kind==='verdict'&&phase===1){
  if(!q.anchor||!efAct1Sight(s,hero,q.anchor))return false;efAct1SequenceSeal(s,q.anchor,k,k.radius,1);
  const targets=efAct1NearbyHostiles(s,q.anchor,k.radius).filter(e=>efAct1Sight(s,hero,e.actor.position)).slice(0,3);for(const e of targets)hit(e,k.damage*.24);return targets.length>0;
 }
 // Final target must be an actual survivor of this cast's first/second hit.
 // It remains bounded by current range, facing (Nyx), and obstruction.
 const range=k.range;
 const candidates=efAct1NearbyHostiles(s,hero,range).filter(e=>q.hitIds.has(e.id)&&(k.kind!=='requiem'||e.actor.position.clone().sub(hero).setY(0).normalize().dot(cast.dir)>.50));
 const t=candidates.find(e=>e.id===cast.targetId)||candidates[0];if(!t)return false;
 const point=t.actor.position.clone();
 const origins=k.kind==='requiem'?['hand_l','hand_r'].map(n=>s.lanternreach.hero.root.getObjectByName(n)?.getWorldPosition(new THREE.Vector3())||hero.clone().add(new THREE.Vector3(0,.95,0))):[efAct1StaffTip(s)];
 efAct1SequenceThread(s,origins,point,k);efAct1CombatImpact(s,point,k.color,1.25);
 const ok=hit(t,k.damage*(k.kind==='requiem'?.53:.50));
 if(ok&&k.extraEnabled){
  if(k.kind==='requiem'&&t.alive)t.act1SlowUntil=Math.max(t.act1SlowUntil||0,s.time+1.4);
  if(k.kind==='verdict'){efAct1SequenceSeal(s,point,k,.75,2);const other=efAct1NearbyHostiles(s,point,.75).find(e=>e!==t&&efAct1Sight(s,hero,e.actor.position));if(other)hit(other,Math.max(2,k.damage*.12));}
 }
 return ok;
}

/* Emberforged Edge: temporary palm-bound conjured weapon. The right hand
 * has no finger-joint rig, so the blade floats just beyond the palm on an
 * elemental tether instead of forcing a rigid physical grip. */
const EF_ACT1_OFFHAND_FOLLOW=Object.freeze({
 ring:{mode:'melee',clip:'skill_emberforged_cut_r01',duration:.64,release:.30},
 dragon:{mode:'ranged',clip:'skill_emberforged_cast_r01',duration:.58,release:.25},
 lance:{mode:'ranged',clip:'skill_emberforged_cast_r01',duration:.58,release:.25},
 mark:{mode:'ranged',clip:'skill_emberforged_cast_r01',duration:.58,release:.25},
 verdict:{mode:'ranged',clip:'skill_emberforged_cast_r01',duration:.58,release:.25}
});
function efAct1OffhandActive(s){
 const o=s?.act1?.offhand;return !!(o&&!s.dead&&o.until>s.time&&o.cast.zone===s.lanternreach.zoneId&&!s.lanternreach.zone.safe);
}
function efAct1OffhandClear(s){const o=s?.act1?.offhand;if(!o)return;s.act1.offhand=null;ef194Dispose(o.mesh);}
function efAct1OffhandBlade(T,k,bolt=false){
 const g=new T.Group(),stage=efAct1ComboStage(k),color=k.choices?.some(t=>t.choiceId==='emberforged-furnace'||t.choiceId==='emberforged-inferno')?0xff9c46:0xffad59;
 g.name=bolt?'Emberforged · released elemental shard':'Emberforged Edge · palm-bound spectral blade';
 // Closed faceted crystal, layered pale edge and central molten ridge.
 const shape=new T.Shape();shape.moveTo(-.027,.02);shape.lineTo(-.061,.13);shape.lineTo(-.040,.25);shape.lineTo(0,.46);shape.lineTo(.061,.21);shape.lineTo(.032,.085);shape.closePath();
 const geo=new T.ExtrudeGeometry(shape,{depth:.018,bevelEnabled:true,bevelThickness:.008,bevelSize:.008,bevelSegments:1,steps:1});geo.rotateX(Math.PI/2);
 const core=new T.Mesh(geo,new T.MeshBasicMaterial({color,transparent:true,opacity:.76,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,toneMapped:false}));g.add(core);
 const ridge=new T.Mesh(new T.ConeGeometry(.018,.41,5),efAct1RingMaterial(T,0xffedbf,.95));ridge.rotation.x=Math.PI/2;ridge.position.z=.225;g.add(ridge);
 for(let i=0;i<3+stage;i++){const tooth=new T.Mesh(new T.ConeGeometry(.022,.10,4),efAct1RingMaterial(T,i%2?0xff9a39:0xffd48b,.66));tooth.rotation.set(Math.PI/2,0,(i%2?.3:-.3));tooth.position.set((i%2?1:-1)*(.035-i*.002),.008,.11+i*.035);g.add(tooth);}
 if(!bolt){const collar=new T.Mesh(new T.TorusGeometry(.042,.005,6,24),efAct1RingMaterial(T,0xffc078,.8));collar.position.z=.014;g.add(collar);
  const tie=new T.Mesh(new T.TorusGeometry(.033,.003,5,20),efAct1RingMaterial(T,0xffdba7,.6));tie.position.z=-.025;g.add(tie);}
 if(bolt)g.scale.setScalar(.72);
 return g;
}
function efAct1OffhandStart(s,cast){
 const k=cast.skill;if(k.hero!=='aeloria'||s.dead||s.lanternreach.zone.safe)return false;
 const hand=s.lanternreach.hero.root.getObjectByName('hand_r');if(!hand?.isBone)return false;
 efAct1OffhandClear(s);const mesh=efAct1OffhandBlade(THREE,k);mesh.position.set(.072,-.058,.015);hand.add(mesh);
 s.act1.offhand={cast,mesh,until:s.time+k.stanceDuration};ef194Status('Emberforged Edge · '+k.stanceDuration.toFixed(0)+'s weapon stance');return true;
}
function efAct1OffhandTick(s){
 const o=s.act1.offhand;if(!o)return;if(!efAct1OffhandActive(s)){efAct1OffhandClear(s);return;}
 const pulse=.93+.07*Math.sin(s.time*9);o.mesh.scale.setScalar(pulse);
}
function efAct1OffhandBeginFollow(s,cast){
 if(cast.offhandPhase||!cast.offhandSource||!efAct1OffhandActive(s)||s.act1.offhand.cast.id!==cast.offhandSource)return false;
 const config=EF_ACT1_OFFHAND_FOLLOW[cast.skill.kind];if(!config||!s.lanternreach.hero.clips[config.clip]||s.act1.offhand.until<=s.time+config.release)return false;
 const range=config.mode==='melee'?1.85:5.2,enemy=efAct1MobTarget(s,range,s.monsters.find(e=>e.id===cast.targetId));
 if(!enemy)return false;const dir=enemy.actor.position.clone().sub(s.hero.position).setY(0);if(dir.lengthSq()<1e-6)return false;dir.normalize();
 cast.dir.copy(dir);s.hero.rotation.y=Math.atan2(dir.x,dir.z);s.look.copy(dir);cast.animationClip=config.clip;
 cast.offhandPhase={mode:config.mode,releaseAt:s.time+config.release,targetId:enemy.id,released:false};
 cast.endAt=s.time+config.duration;s.lanternreach.hero.resetAnimation(config.clip,true);return true;
}
function efAct1OffhandRelease(s,cast){
 const o=s.act1.offhand,p=cast.offhandPhase;if(!p||!efAct1OffhandActive(s)||o.cast.id!==cast.offhandSource)return false;
 const k=o.cast.skill,t=s.monsters.find(e=>e.id===p.targetId&&e.alive),origin=s.hero.position,range=p.mode==='melee'?Math.min(2.15,k.radius):Math.min(6.0,k.range);
 if(p.mode==='melee'){
  if(!t||Math.hypot(t.actor.position.x-origin.x,t.actor.position.z-origin.z)>range||!efAct1Sight(s,origin,t.actor.position))return false;
  if(t.actor.position.clone().sub(origin).setY(0).normalize().dot(cast.dir)<.45)return false;
  const T=THREE,g=new T.Group(),m=efAct1ArcMesh(T,range,0.78,.88,.87,0xffab57,.90);g.position.copy(origin);g.rotation.y=Math.atan2(cast.dir.x,cast.dir.z);g.add(m);
  efAct1SkillFxAdd(s,g,.31,f=>{m.material.opacity=.9*(1-f.age/f.life);},true);
  const hit=efAct1SkillStrike(s,t,k,o.cast.id);if(hit){efAct1CombatImpact(s,t.actor.position,k.color,1.1);if(k.extraEnabled){const other=efAct1NearbyHostiles(s,t.actor.position,.85).find(e=>e!==t);if(other)efAct1SkillStrike(s,other,k,o.cast.id,Math.max(2,Math.round(k.damage*.3)));}}return hit;
 }
 const hand=o.mesh.parent;if(!hand?.isBone)return false;hand.updateWorldMatrix(true,false);
 const point=o.mesh.localToWorld(new THREE.Vector3(0,0,.38)),target=t&&efAct1Sight(s,origin,t.actor.position)?t:null;
 if(!target)return false;const direction=target.actor.position.clone().sub(point).setY(0);if(direction.lengthSq()<1e-6)return false;direction.normalize();
 // Shared projectile simulation performs actual segment, floor and line-of-sight checks.
 const payload={id:o.cast.id,skill:{...k,kind:'offhand-bolt',range},zone:cast.zone,dir:direction,hitIds:new Set(),totalHits:0};
 efAct1ExpandedProjectile(s,payload,direction,point,0);return true;
}
/* Rebound Crescent: one accepted cast; collision-limited forward movement,
 * one real contact kick, then recoil and a separate short AoE swipe marker.
 * The clip owns root-relative airborne leg pose; gameplay owns XZ travel. */
function efAct1ReboundMove(s,cast,amount){
 if(!Number.isFinite(amount)||Math.abs(amount)<1e-6||s.dead||s.lanternreach.zoneId!==cast.zone||s.lanternreach.zone.safe)return 0;
 const p=s.hero.position,old=p.clone(),circles=s.monsters.filter(e=>e.alive).map(e=>({actor:{root:e.actor},pin:{radius:e.def.radius}}));
 const next=efB17CivicMove(s.lanternreach.collision,p,cast.dir.x*amount,cast.dir.z*amount,circles);
 if(s.lanternreach.zoneId==='ashwatch-rise'&&next.z<=18)return 0;
 p.copy(next);return Math.max(0,(p.x-old.x)*cast.dir.x*Math.sign(amount)+(p.z-old.z)*cast.dir.z*Math.sign(amount));
}
function efAct1ReboundMovement(s,cast){
 const t=Math.max(0,s.time-cast.start),q=cast.rebound;
 if(t>=.15&&!cast.released){const progress=Math.min(1,(t-.15)/.19),plan=q.forwardGoal*progress,step=Math.max(0,plan-q.forwardPlanned);q.forwardPlanned=plan;q.forwardActual+=efAct1ReboundMove(s,cast,step);}
 if(t>=.35&&q.kickHit&&!q.swipe){const progress=Math.min(1,(t-.35)/.30),plan=1.0*progress,step=Math.max(0,plan-q.backPlanned);q.backPlanned=plan;q.backActual+=efAct1ReboundMove(s,cast,-step);}
}
function efAct1ReboundKick(s,cast){
 const k=cast.skill,q=cast.rebound,p=s.hero.position,t=s.monsters.find(e=>e.id===cast.targetId&&e.alive);
 if(!t)return false;
 const rel=t.actor.position.clone().sub(p).setY(0),distance=rel.length();
 if(distance<=0||distance>1.35||rel.normalize().dot(cast.dir)<.66||!efAct1Sight(s,p,t.actor.position))return false;
 q.kickHit=efAct1SkillStrike(s,t,k,cast.id,Math.ceil(k.damage*.56));
 if(q.kickHit){efAct1CombatImpact(s,t.actor.position,k.color,1.4);const T=THREE,g=new T.Group(),sparks=efAct1ColorPoints(T,12,0xe0c9ff,.078),a=sparks.userData.positions;g.position.copy(p).addScaledVector(cast.dir,.85);g.position.y+=.66;g.add(sparks);efAct1SkillFxAdd(s,g,.28,(f)=>{const u=f.age/f.life;for(let i=0;i<a.length/3;i++){const w=i*2.39996;a[3*i]=Math.sin(w)*u*.62;a[3*i+1]=Math.cos(w)*u*.55;a[3*i+2]=cast.dir.z*u*.34;}sparks.geometry.attributes.position.needsUpdate=true;sparks.material.opacity=1-u;});}
 return q.kickHit;
}
function efAct1ReboundSwipe(s,cast,echo=false){
 const k=cast.skill,p=s.hero.position,reach=k.radius*(echo?.72:1),hit=efAct1NearbyHostiles(s,p,reach).filter(e=>e.actor.position.clone().sub(p).setY(0).normalize().dot(cast.dir)>=Math.cos(k.sweepTheta||1.2)).slice(0,3);
 efAct1ArcVfx(s,cast,echo);
 for(const e of hit)efAct1SkillStrike(s,e,k,cast.id,echo?Math.max(2,Math.round(k.damage*.16)):Math.max(1,Math.floor(k.damage*.44)));
}
