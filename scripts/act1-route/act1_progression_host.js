/* Host bridge: only real game actions produce trusted progression evidence.
 * Accepted events/rewards/point spending and resource costs are persisted in
 * the same atomic profile snapshot as the existing Act I state. */
function efAct1LearningHero(){return currentProject?.arpg?.playableHero==='aeloria'?'aeloria':'nyx';}
function efAct1LearningContext(s,extra={},level=s.level){
 return {trusted:true,hero:efAct1LearningHero(),zone:s.lanternreach.zoneId,position:s.hero.position.toArray(),lineOfSight:false,level,...extra};
}
function efAct1LearningTrial(s){
 return makeAct1Progression(EF_ACT1_LEARNING,s.act1.progression?.snapshot()||s.act1.state.progression||null,{hero:efAct1LearningHero(),zone:s.act1.progression?.snapshot()?.zone||s.lanternreach.zoneId,defeated:s.act1.state.defeated,level:s.level});
}
function efAct1LearningApplyReward(stats,effects=[]){
 for(const e of effects)if(e&&['reward','quest-reward','learning-reward','progression-reward'].includes(e.type)&&Number.isSafeInteger(e.xp)&&Number.isSafeInteger(e.gold)&&e.xp>=0&&e.gold>=0&&e.xp<=50&&e.gold<=20)stats=efAct1Give(stats,e.xp,e.gold);
 return stats;
}
function efAct1LearningLevel(s,trial,stats){
 // Level evidence only from the already computed authoritative game stats.
 if(stats.level!==s.level){const r=trial.apply({type:'level-up',level:stats.level},efAct1LearningContext(s,{},stats.level));if(!r.ok)throw Error('Learning level award rejected: '+r.reason);}
}
function efAct1LearningRefresh(s){
 efAct1RefreshClassSkills(s);
 if(!s.dead&&!s.act1.loading&&!s.act1.talk){const v=efAct1LearningView(s,'desktop');if(v?.hint||v?.text)s.quest=String(v.hint||v.text).slice(0,180);}
}
function efAct1ProgressionApply(s,event,extra={},statsTransform=null){
 if(!s?.act1?.progression)return {ok:false,changed:false,reason:'No learning session'};
 try{
 const trial=efAct1LearningTrial(s),result=trial.apply(event,efAct1LearningContext(s,extra));
 if(!result.ok||!result.changed)return result;
 const snap=efAct1Snapshot(s);let stats=statsTransform?statsTransform({...snap.stats}):{...snap.stats};
 stats=efAct1LearningApplyReward(stats,result.effects);efAct1LearningLevel(s,trial,stats);snap.stats=stats;snap.progression=trial.snapshot();
 efAct1SaveData(s,snap);s.act1.progression=trial;Object.assign(s,stats);efAct1LearningRefresh(s);
 return result;
 }catch(e){ef194Status('Learning progress not saved: '+e.message);return {ok:false,changed:false,reason:String(e.message)};}
}
function efAct1LearningView(s,controls){
 if(!s?.act1?.progression)return null;
 return s.act1.progression.view({zone:s.lanternreach.zoneId,controls,hearthcrossObjectives:s.act1.questSystem.objectives()});
}
function efAct1LearningNearby(s){
 if(!s?.act1?.progression||s.dead)return null;
 const target=s.act1.progression.nearby({zone:s.lanternreach.zoneId,position:s.hero.position.toArray(),lineOfSight:true});
 if(!target)return null;
 const cx=efAct1QuestContext(s,target);
 if(!cx.lineOfSight)return null;
 return {kind:'learning',target:{...target,sourceType:'learning'},d:Math.hypot(target.position[0]-s.hero.position.x,target.position[2]-s.hero.position.z)};
}
function efAct1DialogueView(s){
 const target=s?.act1?.talk;if(!target)return null;
 const context=efAct1QuestContext(s,target);
 return target.sourceType==='learning'?s.act1.progression.dialogue(target.id,{...context,hero:efAct1LearningHero()}):s.act1.questSystem.view(target.id,context);
}
function efAct1DialogueAction(s,command){
 const target=s?.act1?.talk;if(!target)return {ok:false,reason:'No active conversation'};
 if(target.sourceType==='learning')return efAct1ProgressionApply(s,command,efAct1QuestContext(s,target));
 return efAct1QuestApply(s,command,efAct1QuestContext(s,target));
}
function efAct1TryUpgrade(s,id=null){
 const k=efAct1SkillData(s,id);const r=efAct1ProgressionApply(s,k.upgradeCommand);
 ef194Status(r.ok&&r.changed?'Skill advanced: '+k.label:(r.reason||'Skill upgrade unavailable'));efAct1Hud(s);return r.ok&&r.changed;
}
function efAct1TryAdvance(s,tierId,choiceId,id=null){
 const k=efAct1SkillData(s,id);const r=efAct1ProgressionApply(s,{type:'advance-skill',skillId:k.id,tierId,choiceId});
 ef194Status(r.ok&&r.changed?'Skill path chosen: '+k.label:(r.reason||'Advancement unavailable'));efAct1Hud(s);return r.ok&&r.changed;
}
