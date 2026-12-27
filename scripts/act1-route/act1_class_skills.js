/* Act I original starter class skills. Gameplay-only, no external assets.
 * The progression journal owns unlock/rank/XP/points; the session owns the
 * animation, cost, cooldown, targeting, particles and transient projectiles. */
const EF_ACT1_CLASS_SKILLS=Object.freeze({
 'void-crescent':Object.freeze({id:'void-crescent',hero:'nyx',label:'Void Crescent',clip:'skill_void_crescent_r01',duration:.78,release:.25,cost:12,cooldown:3.2,range:3.7,radius:3.7,damage:14,color:0x9a57fd,extra:'void-ripple'}),
 'ember-whelp':Object.freeze({id:'ember-whelp',hero:'aeloria',label:'Ember Whelp',clip:'skill_ember_whelp_r01',duration:.9,release:.32,cost:15,cooldown:3.6,range:6.3,radius:.9,damage:16,color:0xff8943,extra:'ember-burst'})
});
function efAct1SkillData(s){
 const hero=currentProject?.arpg?.playableHero==='aeloria'?'aeloria':'nyx',def=EF_ACT1_CLASS_SKILLS[hero==='nyx'?'void-crescent':'ember-whelp'];
 const info=s?.act1?.progression?.skill(def.id)||{id:def.id,label:def.label,unlocked:false,rank:1,masteryXP:0,modifiers:{},unlockedEffects:[]};
 const mod=info.modifiers||{},safe=(v,a,b,d=0)=>Number.isFinite(v)?Math.max(a,Math.min(b,v)):d;
 const extras=Array.isArray(info.unlockedEffects)?info.unlockedEffects.map(x=>typeof x==='string'?x:x?.id):[];
 return {...def,...info,id:def.id,label:def.label,clip:def.clip,duration:def.duration,release:def.release,hero:def.hero,
  damage:Math.max(1,Math.round(def.damage+safe(mod.damageBonus,0,30))),
  range:def.range+safe(mod.rangeBonus,0,3),radius:def.radius+safe(mod.radiusBonus,0,3),
  cost:Math.max(1,Math.round(def.cost+safe(mod.costDelta,-8,8))),
  cooldown:Math.max(.9,def.cooldown*safe(mod.cooldownFactor,.55,1.4,1)),
  extraEnabled:extras.includes(def.extra)};
}
function efAct1RefreshClassSkills(s){
 const k=efAct1SkillData(s);s.classSkills=k.unlocked?[{id:k.id,label:k.label,unlocked:true}]:[];s.skillPoints=Number(k.pointsAvailable)||0;
}
function efAct1MobTarget(s,range,preferred=null){
 if(!s?.act1||!s.lanternreach.map)return null;const p=s.hero.position;
 const valid=e=>e?.alive&&s.monsters.includes(e)&&Math.hypot(e.actor.position.x-p.x,e.actor.position.z-p.z)<=range&&efAct1Sight(s,p,e.actor.position);
 if(valid(preferred))return preferred;
 return s.monsters.filter(valid).sort((a,b)=>a.actor.position.distanceToSquared(p)-b.actor.position.distanceToSquared(p)||a.id.localeCompare(b.id))[0]||null;
}
function efAct1CastSkill(s,id=null,enemy=null){
 if(!s?.act1||!s.lanternreach.map||s.dead||s.act1.loading||s.act1.talk||paused||ef639VRModal(s)||s.lanternreach.zone.safe||s.cooldowns.bolt>0||s.act1.attack||s.act1.classCast)return false;
 const k=efAct1SkillData(s);if(!k.unlocked||id&&id!==k.id||!s.lanternreach.hero.clips[k.clip]){ef194Status(k.unlocked?'Class animation unavailable.':'Defeat a foe to awaken your first class skill.');return false;}
 if(s.mana<k.cost){ef194Status('Not enough mana for '+k.label);return false;}
 const castId=s.act1.progression?.nextCastId(k.id);if(!castId)return false;
 const p=s.hero.position,enemyTarget=efAct1MobTarget(s,k.range,enemy),look=enemyTarget?enemyTarget.actor.position.clone().sub(p).setY(0):new THREE.Vector3(Math.sin(s.hero.rotation.y),0,Math.cos(s.hero.rotation.y));
 if(look.lengthSq()<1e-7)look.set(0,0,-1);look.normalize();
 // Persist mana cost and accepted cast serial in the same progression record.
 // If the record cannot be saved, the effect, animation and cooldown never start.
 const accepted=efAct1ProgressionApply(s,{type:'skill-cast',skillId:k.id,castId},{},stats=>({...stats,mana:stats.mana-k.cost}));
 if(!accepted?.ok||!accepted.changed)return false;
 s.target=null;s.attackTarget=null;s.hero.rotation.y=Math.atan2(look.x,look.z);s.look.copy(look);s.cooldowns.bolt=k.cooldown;
 s.act1.classCast={id:castId,skill:k,dir:look.clone(),targetId:enemyTarget?.id||null,zone:s.lanternreach.zoneId,start:s.time,releaseAt:s.time+k.release,endAt:s.time+k.duration,released:false};
 s.lanternreach.hero.resetAnimation(k.clip,true);
 ef194Status(k.label+' · '+k.cost+' mana');return true;
}
function efAct1SkillFxAdd(s,mesh,life,tick){
 s.act1.skillFx=s.act1.skillFx||[];if(s.act1.skillFx.length>=8){const prev=s.act1.skillFx.shift();ef194Dispose(prev.mesh);}
 s.group.add(mesh);s.act1.skillFx.push({mesh,life,age:0,tick});
}
function efAct1SkillClear(s){if(!s?.act1)return;for(const f of s.act1.skillFx||[])ef194Dispose(f.mesh);s.act1.skillFx=[];s.act1.classCast=null;}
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
function efAct1ArcMesh(T,radius,theta=1.16,inner=.78,height=.88,color=0xc28bff,opacity=.88){
 const n=36,pos=[],idx=[],colors=[],base=new T.Color(color);
 for(let i=0;i<=n;i++){
  const u=i/n,a=(u*2-1)*theta,taper=Math.max(.015,Math.pow(Math.sin(Math.PI*u),.55)),r=radius*(.81+.14*Math.sin(Math.PI*u));
  const innerR=r-(1-inner)*radius*taper;
  for(const [rr,edge] of [[innerR,0],[r,1]]){
   pos.push(Math.sin(a)*rr,height+.18*Math.sin(a)+edge*.035,Math.cos(a)*rr);
   const c=base.clone().multiplyScalar((.18+.82*taper)*(edge?1:.32));colors.push(c.r,c.g,c.b);
  }
  if(i<n){const q=i*2;idx.push(q,q+1,q+2,q+1,q+3,q+2);}
 }
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setIndex(idx);geo.computeBoundingSphere();
 const mat=new T.MeshBasicMaterial({vertexColors:true,transparent:true,opacity,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending});
 return new T.Mesh(geo,mat);
}
function efAct1ArcVfx(s,cast,ripple=false){
 const T=THREE,group=new T.Group(),r=ripple?cast.skill.radius*.72:cast.skill.radius;
 group.name=ripple?'Void ripple · class mastery':'Void Crescent · dual-blade arc';group.position.copy(s.hero.position);group.rotation.y=Math.atan2(cast.dir.x,cast.dir.z);
 const outer=efAct1ArcMesh(T,r,1.18,.79,.88,ripple?0x8b52dd:0xaa62fa,ripple?.62:.9);
 const rim=efAct1ArcMesh(T,r*1.015,1.13,.965,.92,0xe0b6ff,.95);
 const trail=efAct1ArcMesh(T,r*.80,1.25,.79,.77,0x5330c7,.62);
 const sparks=efAct1ColorPoints(T,26,0xcdb0ff,.085);
 group.add(outer,rim,trail,sparks);const data=sparks.userData.positions;
 const seeds=Array.from({length:26},(_,i)=>{const a=(i/25*2-1)*1.2;return{a:a+.08*Math.sin(i*4.618),r:r*(.72+.18*Math.sin(i*2.12)**2),h:.68+.3*Math.sin(i*2.44)**2,v:.6+.6*(i%5)/4};});
 efAct1SkillFxAdd(s,group,ripple?.48:.43,(f)=>{const t=f.age/f.life;group.scale.setScalar(.91+t*.18);outer.material.opacity=Math.max(0,.86*(1-t));rim.material.opacity=Math.max(0,1-t*1.2);trail.material.opacity=.6*(1-t);sparks.material.opacity=1-t;for(let i=0;i<seeds.length;i++){const q=seeds[i],rr=q.r+t*q.v;data[i*3]=Math.sin(q.a)*rr;data[i*3+1]=q.h+t*.55;data[i*3+2]=Math.cos(q.a)*rr;}sparks.geometry.attributes.position.needsUpdate=true;});
}
function efAct1StaffTip(s){
 const bone=s.lanternreach.hero.root.getObjectByName('staff');if(bone?.isBone){bone.updateWorldMatrix(true,false);return bone.localToWorld(new THREE.Vector3(-.19372595,.61340210,.06457838));}
 return s.hero.position.clone().add(new THREE.Vector3(0,1.45,0));
}
function efAct1EmberBody(T){
 const group=new T.Group(),pos=[],idx=[];const rings=[[-.43,.008],[-.26,.045],[-.09,.098],[.08,.14],[.20,.118],[.31,.072],[.38,.025]],n=9;
 for(let j=0;j<rings.length;j++){const [z,r]=rings[j];for(let i=0;i<n;i++){const a=i/n*Math.PI*2;pos.push(Math.cos(a)*r,Math.sin(a)*r*.84,z);}if(j){for(let i=0;i<n;i++){const a=(j-1)*n+i,b=(j-1)*n+(i+1)%n,c=j*n+i,d=j*n+(i+1)%n;idx.push(a,b,c,b,d,c)}}}
 for(let i=1;i<n-1;i++)idx.push(0,i+1,i,(rings.length-1)*n,(rings.length-1)*n+i,(rings.length-1)*n+i+1);
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();
 const core=new T.Mesh(g,new T.MeshBasicMaterial({color:0xffce83,transparent:true,opacity:.96,blending:T.AdditiveBlending,depthWrite:false}));group.add(core);const aura=new T.Mesh(new T.SphereGeometry(.27,12,8),new T.MeshBasicMaterial({color:0xff7b28,transparent:true,opacity:.25,depthWrite:false,blending:T.AdditiveBlending}));aura.scale.set(.85,.75,1.85);aura.position.z=-.05;group.add(aura);
 // A distinct twin flame fin, styled like a tiny wing/dragon-head silhouette.
 for(const side of [-1,1]){const p=[0,.03,.14,side*.26,.13,-.10,side*.14,-.02,-.16,0,-.05,-.18];const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p,3));geo.setIndex([0,1,2,0,2,3]);geo.computeVertexNormals();const fin=new T.Mesh(geo,new T.MeshBasicMaterial({color:0xff6b27,transparent:true,opacity:.78,side:T.DoubleSide,depthWrite:false,blending:T.AdditiveBlending}));group.add(fin);}
 group.scale.setScalar(1.45);return group;
}
function efAct1EmberImpact(s,point,strong=false){
 const T=THREE,mesh=new T.Group(),p=efAct1ColorPoints(T,strong?32:20,strong?0xffb65a:0xff7c34,.1);mesh.position.copy(point);mesh.add(p);const data=p.userData.positions,n=data.length/3;
 efAct1SkillFxAdd(s,mesh,strong?.55:.4,(f)=>{const t=f.age/f.life;p.material.opacity=1-t;for(let i=0;i<n;i++){const a=i*2.39996,r=(.2+.8*(i%7)/7)*(t*(strong?1.45:1));data[3*i]=Math.cos(a)*r;data[3*i+1]=.1+(i%4)*.09+t*1.25-t*t*.45;data[3*i+2]=Math.sin(a)*r;}p.geometry.attributes.position.needsUpdate=true;});
}
function efAct1SkillStrike(s,enemy,k,castId,damage=k.damage){
 if(!enemy?.alive||!s.monsters.includes(enemy))return false;
 return efAct1DamageEnemy(s,enemy,damage,{type:'skill-hit',skillId:k.id,castId,mobId:enemy.id});
}
function efAct1CrescentHit(s,cast){
 const k=cast.skill,p=s.hero.position;efAct1ArcVfx(s,cast);
 const hit=s.monsters.filter(e=>{if(!e.alive)return false;const v=e.actor.position.clone().sub(p).setY(0),d=v.length();return d>0&&d<=k.radius+.15&&v.normalize().dot(cast.dir)>=Math.cos(1.20)&&efAct1Sight(s,p,e.actor.position)}).sort((a,b)=>a.actor.position.distanceToSquared(p)-b.actor.position.distanceToSquared(p)||a.id.localeCompare(b.id)).slice(0,3);
 for(const e of hit)efAct1SkillStrike(s,e,k,cast.id);
 if(k.extraEnabled){
  // Automatic rank milestone: one short delayed ripple, same cast ID (no
  // extra mastery XP), only enemies remaining in reach and line of sight.
  const T=THREE,o=new T.Group();o.name='Void mastery delay';o.position.copy(p);const origin=p.clone();let done=false;
  efAct1SkillFxAdd(s,o,.52,(f)=>{if(!done&&f.age>=.23){done=true;efAct1ArcVfx(s,cast,true);for(const e of hit){if(e.alive&&e.actor.position.distanceTo(origin)<=k.radius+.35&&efAct1Sight(s,origin,e.actor.position))efAct1SkillStrike(s,e,k,cast.id,Math.max(2,Math.round(k.damage*.24)));}}});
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
  const y=T.MathUtils.lerp(start.y,floor+.82,Math.min(1,d/2.7));mesh.position.set(x,y,z);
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
 const a=s.act1,cast=a.classCast;if(cast&&!cast.released&&s.time>=cast.releaseAt){cast.released=true;if(cast.skill.hero==='nyx')efAct1CrescentHit(s,cast);else efAct1EmberLaunch(s,cast);}
 if(cast&&s.time>=cast.endAt)a.classCast=null;
 efAct1SkillFxTick(s,dt);
}
