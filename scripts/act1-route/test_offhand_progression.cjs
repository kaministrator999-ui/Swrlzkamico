const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');const {makeAct1Progression:make,validateProgressionSnapshot:validate,assertProgressionMonotonic:mono}=require('./act1-progression.cjs');
const load=n=>JSON.parse(fs.readFileSync(path.join(__dirname,'Act-I-Learning-Manifest-R0'+n+'.json')));
const m=load(4),zone='sable-hollow',mob='sable-hollow-g01-m01',mob2='sable-hollow-g02-m01',id='emberforged-edge',ctx={trusted:true,hero:'aeloria',zone,level:1};
for(const hero of ['nyx','aeloria'])for(const rev of [1,2,3]){
 const before=make(load(rev),null,{hero,zone,level:1});const c={...ctx,hero};assert(before.apply({type:'defeat',mobId:mob},c).ok);
 const old=before.snapshot(),after=make(m,old,{hero,zone,level:1,defeated:[mob]});assert.equal(after.catalog().length,7);assert(mono(m,old,after.snapshot()));for(const k of Object.keys(old.abilities))assert.deepEqual(old.abilities[k],after.snapshot().abilities[k]);if(hero==='aeloria')assert.equal(after.skill(id).rank,1);else assert.equal(after.skill(id),null);
}
const x=make(m,null,{hero:'aeloria',zone,level:1});assert.equal(x.skill(id).rank,0);assert(x.apply({type:'defeat',mobId:mob},ctx).ok);
let cast=x.nextCastId(id);assert(x.apply({type:'skill-cast',skillId:id,castId:cast},ctx).changed);assert.equal(x.skill(id).masteryXP,0,'conjure alone never grants mastery');assert(x.apply({type:'skill-hit',skillId:id,castId:cast,mobId:mob2},ctx).changed);assert(!x.apply({type:'skill-hit',skillId:id,castId:cast,mobId:mob},ctx).changed);assert.equal(x.skill(id).masteryXP,1);
assert(x.apply({type:'level-up',level:10},{...ctx,level:10}).ok);for(let j=0;j<54;j++){cast=x.nextCastId(id);assert(x.apply({type:'skill-cast',skillId:id,castId:cast},ctx).ok);assert(x.apply({type:'skill-hit',skillId:id,castId:cast,mobId:mob2},ctx).ok);}
for(let j=2;j<=7;j++){assert(x.apply(x.skill(id).upgradeCommand,ctx).ok);if(j===3)assert(x.skill(id).unlockedEffects.includes('emberforged-afterglow'));if(j===4||j===7){const k=x.skill(id),tier=k.choices.find(t=>t.id===k.awaitingTier);assert(x.apply({type:'advance-skill',skillId:id,tierId:tier.id,choiceId:tier.choices[1].id},ctx).ok);}}
assert.equal(x.skill(id).modifiers.durationBonus,2);assert.equal(x.skill(id).modifiers.cooldownFactor,.82);
assert.throws(()=>{const bad=x.snapshot();delete bad.abilities[id];validate(m,bad)});
const before=x.snapshot(),resumed=make(m,before,{hero:'aeloria',zone,level:10,defeated:[mob]});assert.deepEqual(resumed.snapshot(),before);
console.log('PASS R01/R02/R03 migration both heroes, exact early defeat unlock, no empty-cast XP, independent offhand damage mastery dedupe, rank3 afterglow, duration/refresh tier choices, persisted state');
