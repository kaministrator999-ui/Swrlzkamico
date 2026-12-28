const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {makeAct1Progression:make,validateProgressionSnapshot:validate}=require('./act1-progression.cjs');
const base=JSON.parse(fs.readFileSync(path.join(__dirname,'Act-I-Learning-Manifest-R06.json'))),initial=JSON.stringify(base),source=fs.readFileSync(path.join(__dirname,'ability_arena.js'),'utf8');
const zoneSrc=source.slice(source.indexOf('const EF_ACT1_ARENA_ZONE'),source.indexOf('function efAct1ArenaMap'));
const manifestSrc=source.slice(source.indexOf('function efAct1ArenaManifest'),source.indexOf('function efAct1ArenaToggle'));
const ctx={EF_ACT1_LEARNING:base};vm.createContext(ctx);vm.runInContext(zoneSrc+manifestSrc,ctx);
const ids=['arena-rat-single','arena-rat-group-a','arena-rat-group-b','arena-hound-group','arena-hound-isolated'];
const s={lanternreach:{map:{practiceMembers:ids.map((id,i)=>({id,archetype:i<3?'ash-rat':'hollow-hound'}))}}};
const arena=ctx.efAct1ArenaManifest(s);assert.notEqual(arena.registrySHA256,base.registrySHA256);assert.deepEqual(Array.from(arena.zones,z=>z.id),['ability-arena']);assert.deepEqual(Object.keys(arena.mobs),ids);assert.equal(arena.survey.anchors.length,0);assert.equal(arena.cityServices.length,0);assert.equal(arena.hearthcrossIntroductions.length,0);
for(const hero of ['nyx','aeloria']){
 let x=make(arena,null,{hero,zone:'ability-arena',level:1}),story=make(base,null,{hero,zone:'sable-hollow',level:1});const c={trusted:true,hero,zone:'ability-arena',level:1},storyCtx={...c,zone:'sable-hollow'};
 assert(x.catalog().every(k=>k.unlocked&&k.rank===1));assert.equal(x.catalog().length,8);const id=x.catalog()[0].id;
 for(const mobId of ids){const castId=x.nextCastId(id);assert(x.apply({type:'skill-cast',skillId:id,castId},c).changed);assert(x.apply({type:'skill-hit',skillId:id,castId,mobId},c).changed);}
 assert.equal(x.skill(id).masteryXP,5);assert.equal(story.skill(id).masteryXP,0);assert.equal(story.snapshot().firstDefeat,null);assert.throws(()=>validate(base,x.snapshot()));
 const castId=story.nextCastId(id);assert(story.apply({type:'skill-cast',skillId:id,castId},storyCtx).changed);assert(!story.apply({type:'skill-hit',skillId:id,castId,mobId:ids[0]},storyCtx).ok);assert.equal(story.skill(id).masteryXP,0);
}
assert.equal(JSON.stringify(base),initial);
console.log('PASS separate arena-only zone and five IDs; all class skills available; ephemeral hits on each target; story rejects arena IDs/checkpoints and base manifest unchanged.');
