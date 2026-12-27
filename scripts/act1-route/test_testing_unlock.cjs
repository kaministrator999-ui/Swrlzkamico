const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {makeAct1Progression:make,validateProgressionSnapshot:validate,assertProgressionMonotonic:mono}=require('./act1-progression.cjs');
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,'Act-I-Learning-Manifest-R0'+n+'.json'))),m=load(6),zone='sable-hollow',mob='sable-hollow-g01-m01';
for(const hero of ['nyx','aeloria']){
 const ctx={trusted:true,hero,zone,level:1},x=make(m,null,{hero,zone,level:1,defeated:[]});
 assert.equal(x.snapshot().firstDefeat,null);assert.equal(x.snapshot().earnedLevel,1);assert.equal(x.catalog().length,8);assert(x.catalog().every(k=>k.unlocked&&k.rank===1&&k.masteryXP===0));assert.equal(x.skill().pointsAvailable,0);
 for(const k of x.catalog()){assert(x.apply({type:'skill-assigned',skillId:k.id},ctx).ok);const castId=x.nextCastId(k.id);assert(x.apply({type:'skill-cast',skillId:k.id,castId},ctx).changed);assert.equal(x.skill(k.id).masteryXP,0);}
 assert.equal(x.snapshot().firstDefeat,null);assert.equal(x.snapshot().assigned.length,8);assert(x.view({zone}).text.includes('Every class skill is available'));
 const id=x.catalog()[0].id;let castId=x.nextCastId(id);
 // Rewards and rank gates remain independent of availability.
 for(let i=0;i<3;i++){castId=x.nextCastId(id);assert(x.apply({type:'skill-cast',skillId:id,castId},ctx).changed);assert(x.apply({type:'skill-hit',skillId:id,castId,mobId:mob},ctx).changed);assert(!x.apply({type:'skill-hit',skillId:id,castId,mobId:mob},ctx).changed);}
 assert.equal(x.skill(id).masteryXP,3);assert(!x.skill(id).canUpgrade);assert(x.apply({type:'level-up',level:2},{...ctx,level:2}).ok);assert(x.apply(x.skill(id).upgradeCommand,{...ctx,level:2}).ok);
 const before=x.snapshot(),defeat=x.apply({type:'defeat',mobId:mob},{...ctx,level:2});assert(defeat.changed);assert.equal(defeat.effects.filter(e=>e.type==='skill-unlocked').length,0);assert.equal(x.skill(id).rank,2);assert.deepEqual(x.snapshot().abilities,before.abilities);
 const reopened=make(m,x.snapshot(),{hero,zone,level:2,defeated:[mob]});assert.deepEqual(reopened.snapshot(),x.snapshot());
 for(let rev=1;rev<=5;rev++){
  const old=make(load(rev),null,{hero,zone,level:1,defeated:[]});assert(old.catalog().every(k=>!k.unlocked));const raw=old.snapshot(),next=make(m,raw,{hero,zone,level:1,defeated:[]});assert(next.catalog().every(k=>k.unlocked&&k.rank===1&&k.masteryXP===0));assert.equal(next.snapshot().firstDefeat,null);assert(mono(m,raw,next.snapshot()));
  assert(old.apply({type:'defeat',mobId:mob},ctx).ok);const oldId=old.catalog()[0].id;for(let i=0;i<3;i++){const c=old.nextCastId(oldId);assert(old.apply({type:'skill-cast',skillId:oldId,castId:c},ctx).ok);assert(old.apply({type:'skill-hit',skillId:oldId,castId:c,mobId:mob},ctx).ok);}assert(old.apply({type:'level-up',level:2},{...ctx,level:2}).ok);assert(old.apply(old.skill(oldId).upgradeCommand,{...ctx,level:2}).ok);
  const legacy=old.snapshot(),up=make(m,legacy,{hero,zone,level:2,defeated:[mob]});for(const k of Object.keys(legacy.abilities))assert.deepEqual(up.snapshot().abilities[k],legacy.abilities[k]);assert.equal(up.skill(oldId).rank,2);assert(mono(m,legacy,up.snapshot()));
 }
 const bad=x.snapshot();bad.abilities[id].unlocked=false;bad.abilities[id].rank=0;assert.throws(()=>validate(m,bad));
}
console.log('PASS both level-one profiles start with all 8 skills; selection, every accepted cast before first defeat, no phantom mastery, no first-defeat downgrade, prior R01–R05 migration, rank points and save/reopen preserved.');
