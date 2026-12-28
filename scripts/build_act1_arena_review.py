#!/usr/bin/env python3
"""Apply only against composed R12 native overlay; no production or shared file writes."""
import pathlib,re,sys,shutil,hashlib
source,out=map(pathlib.Path,sys.argv[1:3])
assert not out.exists(), 'Output already exists; cannot overwrite'
for name,sha in [('swrlz-engine-v11.552.js','80f8930d029603cbdb0e60212cba2ed6b83a64631c80d2da8184ce152d4d7b89'),('index.html','78328d4994ee91a6a67aa931b29582f5894d031f65843d3e9646e9925a2ef2ee'),('modeler.html','78328d4994ee91a6a67aa931b29582f5894d031f65843d3e9646e9925a2ef2ee')]: assert hashlib.sha256((source/name).read_bytes()).hexdigest()==sha,'Wrong R12 input '+name
shutil.copytree(source,out)
p=out/'swrlz-engine-v11.552.js';s=p.read_text()
def rep(a,b):
 global s
 n=s.count(a)
 if n!=1:raise ValueError(f'anchor {a[:100]} count {n}')
 s=s.replace(a,b)
rep("if(efStarterSpec(variant)?.map==='act1')return efAct1Prepare(THREE,{variant,onProgress,restore});","if(efStarterSpec(variant)?.map==='arena')return efAct1Prepare(THREE,{variant,onProgress,restore:null});\n "+ "if(efStarterSpec(variant)?.map==='act1')return efAct1Prepare(THREE,{variant,onProgress,restore});")
rows=re.findall(r"^ \['(?:nyx|aeloria)-act1-starter'.*$",s,re.M);assert len(rows)==2
end=rows[-1];newrows=[]
for i,r in enumerate(rows):newrows.append(r.rstrip(',').replace('-act1-starter','-arena-starter').replace("'act1','act1-starter", "'arena','act1-starter").replace(f',{47+i},',f',{49+i},'))
rep(end,end+',\n'+',\n'.join(newrows))
rep("map==='act1'?{schema:","['act1','arena'].includes(map)?{schema:")
rep("mapOptions=['act1','b17','b14','b11','b09']","mapOptions=['act1','arena','b17','b14','b11','b09']")
rep("'ef628ACT1','ef628NewCharacter'","'ef628ACT1','ef628ARENA','ef628NewCharacter'")
for name in ['index.html','modeler.html']:
 html=out/name;h=html.read_text();assert h.count('Act I · Begin the journey</label>')==1;html.write_text(h.replace('Act I · Begin the journey</label>','Act I · Begin the journey</label><label><input id="ef628ARENA" name="ef628MapChoice" type="radio" value="arena">Ability Lab · practice only</label>'))
rep("const members=efAct1Members(sourceZone);const mobs=[];","const members=map.practiceMembers||efAct1Members(sourceZone);const mobs=[];")
rep("const starter=efStarterSpec(variant);if(starter?.map!=='act1')throw Error('Not an Act I starter');","const starter=efStarterSpec(variant),arena=starter?.map==='arena';if(starter?.map!=='act1'&&!arena)throw Error('Not an Act I starter');")
rep("let state=efAct1ReadState(restore),zone=efAct1Zone(state.zone),map=null,hero=null,disposed=false;","let state=efAct1ReadState(arena?null:restore),zone=arena?EF_ACT1_ARENA_ZONE:efAct1Zone(state.zone),map=null,hero=null,disposed=false;")
rep("const m=await efAct1BuildMap(THREE,z,onProgress);try{m.mobs", "const m=arena?efAct1ArenaMap(THREE):await efAct1BuildMap(THREE,z,onProgress);try{m.mobs")
rep("const to=efAct1Zone(id);if(!to)throw Error('Unknown Act I zone');","if(arena)throw Error('Arena has no story exits');const to=efAct1Zone(id);if(!to)throw Error('Unknown Act I zone');")
rep("guardian:null,act1:true,get zoneId()", "guardian:null,act1:true,arena,get zoneId()")
rep("let state=efAct1ReadState(currentProject?.arpg?.act1Progress||s.lanternreach.state||null);","const practice=!!s.lanternreach.arena;let state=efAct1ReadState(practice?null:currentProject?.arpg?.act1Progress||s.lanternreach.state||null);")
rep("if(state.zone!==s.lanternreach.zoneId)", "if(practice)state={...state,zone:EF_ACT1_ARENA_ZONE.id,position:null};\n if(state.zone!==s.lanternreach.zoneId)")
rep("s.act1.progression=makeAct1Progression(EF_ACT1_LEARNING,state.progression,", "s.act1.progression=makeAct1Progression(practice?efAct1ArenaManifest(s):EF_ACT1_LEARNING,state.progression,")
rep("return makeAct1Progression(EF_ACT1_LEARNING,s.act1.progression", "return makeAct1Progression(s.act1.arena?efAct1ArenaManifest(s):EF_ACT1_LEARNING,s.act1.progression")
rep("loading:false,talk:null,attack:null,attackIndex:0,lastSave:0};","loading:false,talk:null,attack:null,attackIndex:0,lastSave:0,...(practice?{arena:{attacks:false,mortal:false,hits:0,damage:0,defeats:0}}:{})};")
rep("function efAct1SaveData(s,state){","function efAct1SaveData(s,state){\n if(s.act1?.arena){s.act1.state=state;return state;}")
rep("function efAct1SelectedKey(){","function efAct1SelectedKey(){if(ef194.session?.lanternreach?.arena||currentProject?.arpg?.assetRefs?.schema?.endsWith('v49')||currentProject?.arpg?.assetRefs?.schema?.endsWith('v50'))return null;")
rep("function ef639SkillStoreKey(profile){","function ef639SkillStoreKey(profile){\n if(ef194.session?.lanternreach?.arena)return null;")
rep("stats=efAct1LearningApplyReward(stats,result.effects);","if(!s.act1.arena)stats=efAct1LearningApplyReward(stats,result.effects);")
rep("e.act1Mark=null;}e.hp=Math.max(0,e.hp-damage);","e.act1Mark=null;}if(s.act1.arena){const a=s.act1.arena;a.hits++;a.damage+=damage;e.arenaHits=(e.arenaHits||0)+1;e.arenaDamage=(e.arenaDamage||0)+damage;if(a.mortal)e.hp=Math.max(0,e.hp-damage);else e.hp=e.def.maxHp;ef194Vfx(e.actor.position,0xffb973,.18,.22);if(source)efAct1ProgressionApply(s,source);if(e.hp===0){a.defeats++;s.quest=efAct1ArenaHint(s);e.alive=false;e.aggro=false;e.windup=null;e.deathTime=e.visual.clips[e.def.clipNames.death]?.duration||.8;efAct1MobClip(e,e.def.clipNames.death,0);return true;}s.quest=efAct1ArenaHint(s);e.aggro=a.attacks;e.hitUntil=s.time+.24;e.windup=null;e.attackAt=Math.max(e.attackAt,s.time+.28);efAct1MobClip(e,e.def.clipNames.hit,0);return true;}e.hp=Math.max(0,e.hp-damage);")
rep("if(s.lanternreach.zone.safe||s.dead){e.windup", "if(s.act1.arena&&!s.act1.arena.attacks){e.windup=null;e.aggro=false;efAct1MobClip(e,e.hitUntil>s.time?def.clipNames.hit:def.clipNames.idle,dt);return;}\n if(s.lanternreach.zone.safe||s.dead){e.windup")
rep("function efAct1Nearby(s){\n if(!s.lanternreach.map)return null;","function efAct1Nearby(s){\n if(!s.lanternreach.map)return null;if(s.act1.arena){const d=Math.hypot(s.hero.position.x,s.hero.position.z-1.8);return d<1.25?{kind:'arena',target:{id:'practice-controls',sourceType:'arena',name:'Practice controls'},d}:null;}")
rep("const target=s?.act1?.talk;if(!target)return null;\n const context", "const target=s?.act1?.talk;if(!target)return null;if(s.act1.arena)return efAct1ArenaDialogue(s);\n const context")
rep("const target=s?.act1?.talk;if(!target)return {ok:false,reason:'No active conversation'};","const target=s?.act1?.talk;if(!target)return {ok:false,reason:'No active conversation'};\n if(s.act1.arena)return efAct1ArenaToggle(s,command?.op);")
rep("efAct1RefreshClassSkills(s);\n if(!s.dead", "efAct1RefreshClassSkills(s);\n if(s.act1.arena){s.quest=efAct1ArenaHint(s);return;}\n if(!s.dead")
rep("const k=efAct1SkillData(s),guide=efAct1LearningView", "const k=efAct1SkillData(s),guide=efAct1LearningView")
# Place after normal Hud assignments, before next function. 
i=s.index('function efAct1Hud(s){');j=s.index('\nfunction ',i+10);close=s.rfind('}',i,j)
s=s[:close]+"\n efAct1ArenaHud(s,panel);\n"+s[close:]
rep("if(s.lanternreach.zoneId==='sable-hollow'&&!a.progression.snapshot().moved)", "if(!a.arena&&s.lanternreach.zoneId==='sable-hollow'&&!a.progression.snapshot().moved)")
rep('async function efAct1MapEnemies(', (pathlib.Path(__file__).parent/'act1-route'/'ability_arena.js').read_text()+'\nasync function efAct1MapEnemies(')
p.write_text(s)
