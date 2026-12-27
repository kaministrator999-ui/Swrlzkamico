const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),path=require('path');
const s=fs.readFileSync(path.join(__dirname,'act1_class_skills.js'),'utf8'),a=s.indexOf('const EF_ACT1_OFFHAND_FOLLOW'),b=s.indexOf('/* Rebound Crescent',a);
class V{constructor(x=0,y=0,z=0){Object.assign(this,{x,y,z})}clone(){return new V(this.x,this.y,this.z)}sub(v){this.x-=v.x;this.y-=v.y;this.z-=v.z;return this}copy(v){Object.assign(this,v);return this}setY(y){this.y=y;return this}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}normalize(){const l=Math.sqrt(this.lengthSq());if(l){this.x/=l;this.y/=l;this.z/=l;}return this}dot(v){return this.x*v.x+this.y*v.y+this.z*v.z}}
let hits=[],projectiles=[],disposed=0,reset=[];
const ctx={Math,THREE:{Vector3:V,Group:class{constructor(){this.position=new V;this.rotation={};}add(){}}},efAct1MobTarget:(s,r,e)=>e?.alive&&Math.hypot(e.actor.position.x,e.actor.position.z)<=r?e:null,efAct1Sight:()=>true,ef194Dispose:()=>disposed++,efAct1SkillStrike:(s,e,k,id)=>{hits.push([e.id,k.id,id]);return true},efAct1CombatImpact:()=>{},efAct1SkillFxAdd:()=>{},efAct1ArcMesh:()=>({}),efAct1ExpandedProjectile:(s,c,d,p)=>projectiles.push([c.id,c.skill.kind,d,p])};
vm.createContext(ctx);vm.runInContext(s.slice(a,b),ctx);
const mob={id:'mob',alive:true,actor:{position:new V(0,0,1.5)}};
const mesh={parent:{isBone:true,updateWorldMatrix(){}},localToWorld:p=>p,scale:{setScalar(){}}};
const k={id:'emberforged-edge',hero:'aeloria',radius:1.85,range:5.2,damage:7,extraEnabled:false,color:0xffab57};
const x={time:1,act1:{offhand:{cast:{id:'emberforged-edge:1',zone:'sable',skill:k},mesh,until:10}},lanternreach:{zoneId:'sable',zone:{safe:false},hero:{clips:{skill_emberforged_cut_r01:true,skill_emberforged_cast_r01:true},resetAnimation:c=>reset.push(c)}},hero:{position:new V,rotation:{}},look:new V,monsters:[mob]};
const cast=kind=>({id:'original:1',skill:{kind,hero:'aeloria'},dir:new V(0,0,1),targetId:mob.id,zone:'sable',offhandSource:'emberforged-edge:1'});
let c=cast('ring');assert(ctx.efAct1OffhandBeginFollow(x,c));assert.equal(c.animationClip,'skill_emberforged_cut_r01');assert.equal(c.offhandPhase.mode,'melee');assert.equal(c.offhandPhase.releaseAt,1.3);
x.time=1.3;assert(ctx.efAct1OffhandRelease(x,c));assert.deepEqual(hits,[['mob','emberforged-edge','emberforged-edge:1']]);assert(!ctx.efAct1OffhandBeginFollow(x,c));
c=cast('lance');assert(ctx.efAct1OffhandBeginFollow(x,c));assert.equal(c.offhandPhase.mode,'ranged');assert(ctx.efAct1OffhandRelease(x,c));assert.equal(projectiles[0][0],'emberforged-edge:1');assert.equal(projectiles[0][1],'offhand-bolt');
c=cast('ring');mob.actor.position.z=2.2;assert(!ctx.efAct1OffhandBeginFollow(x,c));mob.actor.position.z=1.5;
x.time=9.9;assert(!ctx.efAct1OffhandBeginFollow(x,cast('ring')),'not enough duration for release');
x.time=10;assert(!ctx.efAct1OffhandActive(x));ctx.efAct1OffhandTick(x);assert.equal(x.act1.offhand,null);assert.equal(disposed,1);assert(!ctx.efAct1OffhandBeginFollow(x,cast('lance')));
console.log('PASS separate melee/ranged marker and real activation cast ID, range gate, no same-phase repeat, time-bounded stance, expiry disposal and return to normal');
