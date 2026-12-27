'use strict';
// Portable deterministic quest reducer. No DOM, inventory creation, clock, random or network.
// See README.md for host authority and atomic save contract.
function makeHearthcrossQuestSystem(manifest, restoredState=null){
 const clone=x=>JSON.parse(JSON.stringify(x));
 if(!manifest||manifest.schema!=='swyrl-hearthcross-quests-v1'||manifest.revision!=='R01'||manifest.zone!=='hearthcross'||!Array.isArray(manifest.quests)||manifest.quests.length!==2)throw Error('Unsupported Hearthcross quest definitions');
 const zone=manifest.zone,definitions=clone(manifest.quests),byId=new Map(definitions.map(q=>[q.id,q])),npcs=new Map(manifest.npcs.map(n=>[n.id,clone(n)])),targets=new Map(manifest.interactionTargets.map(n=>[n.id,clone(n)])),allAnchors=new Map([...npcs,...targets]);
 if(byId.size!==2||npcs.size!==2||targets.size!==1||!byId.has('hc-warm-welcome-r01')||!byId.has('hc-clear-harvest-road-r01'))throw Error('Wrong quest IDs or NPC bindings');
 const defeat=definitions.find(q=>q.objective.type==='defeat'),inspect=definitions.find(q=>q.objective.type==='inspect');
 if(defeat.objective.zone!=='ashgrain-fields'||defeat.objective.count!==2||new Set(defeat.objective.eligibleIds).size!==2||defeat.objective.eligibleIds.length!==2||inspect.objective.count!==1||!targets.has(inspect.objective.anchorId))throw Error('Invalid quest objectives');
 const eligible=new Set(defeat.objective.eligibleIds);
 for(const q of definitions){if(!npcs.has(q.giver)||!npcs.has(q.turnIn)||!q.optional||!Number.isSafeInteger(q.reward.xp)||q.reward.xp<0||q.reward.xp>100||!Number.isSafeInteger(q.reward.gold)||q.reward.gold<0||q.reward.gold>100)throw Error('Invalid quest reward or NPC');}
 const schema='swyrl-hearthcross-quest-state-v1';
 const idForClaim=q=>`hearthcross:R01:${q.id}:reward`;
 const defaultState=()=>({schema,revision:manifest.revision,defeatedIds:[],quests:Object.fromEntries(definitions.map(q=>[q.id,{status:'available',evidence:[],claimId:null}]))});
 function restored(raw){
  if(raw==null)return defaultState();
  if(raw.schema!==schema||raw.revision!==manifest.revision||!Array.isArray(raw.defeatedIds)||new Set(raw.defeatedIds).size!==raw.defeatedIds.length||raw.defeatedIds.some(id=>!eligible.has(id))||!raw.quests||Object.keys(raw.quests).length!==definitions.length)throw Error('Invalid Hearthcross quest save; preserve original and fail closed');
  const next=defaultState();next.defeatedIds=[...raw.defeatedIds];
  for(const q of definitions){const p=raw.quests[q.id],allowed=q.objective.type==='defeat'?eligible:new Set([q.objective.anchorId]);
   if(!p||!['available','active','ready','completed'].includes(p.status)||!Array.isArray(p.evidence)||new Set(p.evidence).size!==p.evidence.length||p.evidence.some(e=>!allowed.has(e))||p.evidence.length>q.objective.count)throw Error('Invalid Hearthcross quest progress');
   if(q.objective.type==='defeat'&&(p.evidence.some(e=>!next.defeatedIds.includes(e))||(p.status!=='available'&&q.objective.creditTrustedPriorDefeats===true&&p.evidence.length!==next.defeatedIds.length)))throw Error('Quest evidence missing trusted defeat ledger');
   if((p.status==='available'&&p.evidence.length!==0)||(p.status==='active'&&p.evidence.length>=q.objective.count)||(['ready','completed'].includes(p.status)&&p.evidence.length!==q.objective.count))throw Error('Inconsistent Hearthcross quest phase');
   if(p.claimId!==(p.status==='completed'?idForClaim(q):null))throw Error('Inconsistent Hearthcross quest claim');
   next.quests[q.id]={status:p.status,evidence:[...p.evidence],claimId:p.claimId};
  }return next;
 }
 let state=restored(restoredState);
 function validInteraction(anchorId,ctx){
  const a=allAnchors.get(anchorId);if(!a)return 'unknown-anchor';
  if(!ctx||ctx.zone!==zone)return 'wrong-zone';
  if(!Array.isArray(ctx.position)||ctx.position.length!==3||ctx.position.some(x=>!Number.isFinite(x)))return 'invalid-position';
  if(Math.hypot(ctx.position[0]-a.position[0],ctx.position[2]-a.position[2])>manifest.interaction.horizontalRange||Math.abs(ctx.position[1]-a.position[1])>manifest.interaction.verticalTolerance)return 'out-of-range';
  if(ctx.lineOfSight!==true)return 'blocked-line-of-sight';return null;
 }
 const progress=(q,p)=>({current:p.evidence.length,total:q.objective.count,objective:q.objective.objectiveText});
 const action=(label,command)=>({label,command});
 function view(anchorId,ctx){
  const reason=validInteraction(anchorId,ctx);if(reason)return {ok:false,reason};
  const npc=npcs.get(anchorId),q=npc?definitions.find(d=>d.giver===anchorId):inspect,p=state.quests[q.id],d=q.dialogue;
  if(npc){const actions=[];if(p.status==='available')actions.push(action(d.acceptLabel,{type:'accept',questId:q.id,anchorId}));else if(p.status==='ready')actions.push(action(d.claimLabel,{type:'claim',questId:q.id,anchorId}));
   return {ok:true,speaker:npc.name,title:q.name,text:d[p.status],status:p.status,questId:q.id,progress:progress(q,p),reward:clone(q.reward),actions};}
  const actions=p.status==='active'? [action(d.targetActionLabel,{type:'inspect',questId:q.id,anchorId})]:[];
  return {ok:true,speaker:targets.get(anchorId).label,title:q.name,text:p.status==='available'?d.targetAvailable:p.status==='active'?d.targetActive:p.status==='ready'?d.targetReady:d.targetCompleted,status:p.status,questId:q.id,progress:progress(q,p),actions};
 }
 function result(ok,reason=null,effects=[]){return {ok,reason,state:clone(state),effects:clone(effects)};}
 function apply(command,context={}){
  if(!command||typeof command.type!=='string')return result(false,'invalid-command');
  const type=command.type;
  if(type==='defeat'){
   if(context.trusted!==true||context.zone!==defeat.objective.zone||command.zone!==defeat.objective.zone)return result(false,'untrusted-or-wrong-zone');
   if(!eligible.has(command.mobId))return result(false,'ineligible-mob');
   if(state.defeatedIds.includes(command.mobId))return result(false,'duplicate-defeat');
   state.defeatedIds.push(command.mobId);const p=state.quests[defeat.id];
   if(p.status==='active'){p.evidence.push(command.mobId);if(p.evidence.length===defeat.objective.count)p.status='ready';}
   return result(true);
  }
  const q=byId.get(command.questId);if(!q)return result(false,'unknown-quest');
  const p=state.quests[q.id],reason=validInteraction(command.anchorId,context);if(reason)return result(false,reason);
  if(type==='accept'){
   if(command.anchorId!==q.giver)return result(false,'wrong-giver');
   if(p.status!=='available')return result(false,'already-accepted');
   p.status='active';
   if(q.objective.type==='defeat'&&q.objective.creditTrustedPriorDefeats===true){p.evidence=state.defeatedIds.slice();if(p.evidence.length===q.objective.count)p.status='ready';}
   return result(true);
  }
  if(type==='inspect'){
   if(q.objective.type!=='inspect'||command.anchorId!==q.objective.anchorId)return result(false,'wrong-objective');
   if(p.status!=='active')return result(false,'objective-inactive');
   p.evidence=[q.objective.anchorId];p.status='ready';return result(true);
  }
  if(type==='claim'){
   if(command.anchorId!==q.turnIn)return result(false,'wrong-turn-in');
   if(p.status==='completed')return result(false,'already-claimed');
   if(p.status!=='ready')return result(false,'objective-incomplete');
   p.status='completed';p.claimId=idForClaim(q);return result(true,null,[{type:'quest-reward',claimId:p.claimId,questId:q.id,xp:q.reward.xp,gold:q.reward.gold}]);
  }
  return result(false,'unknown-command');
 }
 function objectives(){return definitions.filter(q=>state.quests[q.id].status!=='available').map(q=>({id:q.id,title:q.name,status:state.quests[q.id].status,...progress(q,state.quests[q.id])}));}
 function snapshot(){return clone(state);}
 return Object.freeze({view,apply,snapshot,objectives});
}
// Atomic save helper for hosts using profile.xp, profile.gold and per-profile claim IDs.
// Call only with the trusted reducer result; never with caller-controlled reward effects.
function commitHearthcrossQuestResult(profile,result){
 if(!profile||!Number.isSafeInteger(profile.xp)||profile.xp<0||!Number.isSafeInteger(profile.gold)||profile.gold<0)throw Error('Profile XP/gold fields are invalid');
 if(!result?.ok)return {...profile};
 const claims=Array.isArray(profile.hearthcrossQuestClaims)?[...profile.hearthcrossQuestClaims]:[];
 if(new Set(claims).size!==claims.length)throw Error('Duplicate saved claim ledger');
 const phases={available:0,active:1,ready:2,completed:3};
 if(profile.hearthcrossQuests){const old=profile.hearthcrossQuests;const proposed=result.state;for(const [id,previous] of Object.entries(old.quests||{})){const current=proposed?.quests?.[id];if(!current||phases[current.status]<phases[previous.status]||previous.evidence.some(e=>!current.evidence.includes(e))||previous.claimId&&current.claimId!==previous.claimId)throw Error('Stale quest result would roll back saved progress');}if(old.defeatedIds?.some(e=>!proposed.defeatedIds.includes(e)))throw Error('Stale quest result would lose defeats');}
 const next={...profile,hearthcrossQuests:JSON.parse(JSON.stringify(result.state)),hearthcrossQuestClaims:claims};
 for(const e of result.effects||[]){if(e.type!=='quest-reward'||typeof e.claimId!=='string'||!Number.isSafeInteger(e.xp)||e.xp<0||!Number.isSafeInteger(e.gold)||e.gold<0||result.state?.quests?.[e.questId]?.status!=='completed'||result.state.quests[e.questId].claimId!==e.claimId)throw Error('Invalid quest reward effect');if(claims.includes(e.claimId))continue;if(!Number.isSafeInteger(next.xp+e.xp)||!Number.isSafeInteger(next.gold+e.gold))throw Error('Quest reward overflow');next.xp+=e.xp;next.gold+=e.gold;claims.push(e.claimId);}
 return next;
}
if(typeof module==='object'&&module.exports)module.exports={makeHearthcrossQuestSystem,commitHearthcrossQuestResult};
