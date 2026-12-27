/* Act I Learning R01 · deterministic serializable tutorial, mastery and optional road-survey state.
 * Trusted host events only. No engine, localStorage, UI, random values or gameplay-state mutation.
 * Original Hearthcross quest system remains independent. */
const ACT1_LEARNING_SCHEMA='swyrl-act-i-learning-v1',ACT1_LEARNING_REVISION='R01';
const act1LearningClone=v=>JSON.parse(JSON.stringify(v));
const act1LearningInt=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
function act1LearningFail(s){throw Error('Act I learning R01: '+s);}
function act1LearningSkills(m,hero){const v=m.skills[hero];return Array.isArray(v)?v:v?[v]:[];}
function act1LearningDef(m,hero,id){return act1LearningSkills(m,hero).find(x=>x.id===id)||null;}
function act1LearningZones(m){return m.zones.map(z=>z.id);}
function act1LearningKnown(m,zone,mob){return typeof mob==='string'&&Object.hasOwn(m.mobs,mob)&&m.mobs[mob].zone===zone;}
function act1LearningHostile(m,zone){return m.zones.some(z=>z.id===zone&&!z.safe);}
function act1LearningOrdered(values,allowed,label){
 if(!Array.isArray(values)||values.length>allowed.length||new Set(values).size!==values.length||values.some(v=>typeof v!=='string'||!allowed.includes(v)))act1LearningFail('invalid '+label);
 return allowed.filter(v=>values.includes(v));
}
function act1LearningTestingUnlock(m){return m?.revision==='R06'&&m.policies?.unlock==='testing-all-class-skills-at-start';}
function act1LearningSkillRecord(unlocked=false){return {unlocked,rank:unlocked?1:0,masteryXP:0,lastCastSerial:0,casts:[],tierChoices:{}};}
function validateProgressionSnapshot(m,raw){
 if(raw==null)return null;
 if(!raw||typeof raw!=='object'||Array.isArray(raw)||raw.schema!==ACT1_LEARNING_SCHEMA||!(raw.revision===m.revision||m.revision==='R02'&&raw.revision==='R01'||m.revision==='R03'&&['R01','R02'].includes(raw.revision)||m.revision==='R04'&&['R01','R02','R03'].includes(raw.revision)||m.revision==='R05'&&['R01','R02','R03','R04'].includes(raw.revision)||m.revision==='R06'&&['R01','R02','R03','R04','R05'].includes(raw.revision))||raw.registrySHA256!==m.registrySHA256)act1LearningFail('unsupported checkpoint');
 if(!Object.hasOwn(m.skills,raw.hero)||!act1LearningZones(m).includes(raw.zone)||!act1LearningInt(raw.earnedLevel,1,m.masteryPolicy.maxCharacterLevel))act1LearningFail('invalid hero, zone or earned level');
 const zones=act1LearningZones(m),visited=act1LearningOrdered(raw.visited,zones,'visited zones');if(!visited.includes(raw.zone)||!visited.includes(zones[0])||visited.some((v,i)=>v!==zones[i]))act1LearningFail('missing contiguous reached route');
 if(typeof raw.moved!=='boolean')act1LearningFail('invalid movement flag');
 const mob=raw.firstDefeat,hit=raw.firstBasicHit;
 if(mob!==null&&(!Object.hasOwn(m.mobs,mob)||!visited.includes(m.mobs[mob].zone)))act1LearningFail('invalid first defeat');
 if(hit!==null&&(!Object.hasOwn(m.mobs,hit)||!visited.includes(m.mobs[hit].zone)))act1LearningFail('invalid first basic hit');
 const catalog=act1LearningSkills(m,raw.hero),ids=catalog.map(v=>v.id),abilities={},testing=act1LearningTestingUnlock(m);let r=raw.abilities;
 // Only the exact one-skill R01 checkpoint can migrate to the six-skill R02 catalog.
 if(raw.revision!==m.revision){const expected=raw.revision==='R01'?1:raw.revision==='R02'?6:raw.revision==='R03'?(raw.hero==='nyx'?7:6):raw.revision==='R04'?7:raw.revision==='R05'?8:0;if(!r||!expected||Object.keys(r).length!==expected||ids.slice(0,expected).some(id=>!Object.hasOwn(r,id)))act1LearningFail('invalid legacy skill checkpoint');r={...r};for(const id of ids.slice(expected))r[id]={...act1LearningSkillRecord(),unlocked:mob!==null,rank:mob!==null?1:0};}
 if(!r||typeof r!=='object'||Array.isArray(r)||Object.keys(r).length!==ids.length||Object.keys(r).some(id=>!ids.includes(id)))act1LearningFail('invalid class abilities');
 let spent=0;
 for(const def of catalog){
  const a=r[def.id];if(!a||typeof a!=='object'||typeof a.unlocked!=='boolean'||!act1LearningInt(a.rank,0,def.maxRank)||!act1LearningInt(a.masteryXP,0,1000000)||!act1LearningInt(a.lastCastSerial,0,1000000)||a.masteryXP>a.lastCastSerial)act1LearningFail('invalid skill record '+def.id);
  if(a.unlocked!==(a.rank>0)||(!a.unlocked&&(a.masteryXP||a.lastCastSerial)))act1LearningFail('locked skill has progress');
  if(a.unlocked&&a.masteryXP<def.masteryThresholds[a.rank-1])act1LearningFail('rank exceeds mastery');
  const legacy=raw.revision!==m.revision;
  if(testing&&!legacy&&!a.unlocked)act1LearningFail('test-mode class skill must be available');
  if((!testing||legacy)&&(m.revision!=='R01'||def.id===catalog[0].id)&&a.unlocked!==(mob!==null))act1LearningFail('starter unlock lacks defeat evidence');
  if(!Array.isArray(a.casts)||a.casts.length>8||a.casts.length!==Math.min(a.lastCastSerial,8))act1LearningFail('invalid cast ledger');
  const casts=[];let counted=0;for(let i=0;i<a.casts.length;i++){const c=a.casts[i],serial=a.lastCastSerial-a.casts.length+i+1;
   if(!c||c.serial!==serial||typeof c.hit!=='boolean')act1LearningFail('invalid cast serial');if(c.hit)counted++;casts.push({serial,hit:c.hit});
  }if(counted>a.masteryXP)act1LearningFail('cast mastery mismatch');
  const choices={},tc=a.tierChoices;if(!tc||typeof tc!=='object'||Array.isArray(tc)||Object.keys(tc).length>def.tiers.length)act1LearningFail('invalid tier choices');
  for(const [tierId,choiceId] of Object.entries(tc)){const t=def.tiers.find(x=>x.id===tierId);if(!t||a.rank<t.rank||!t.choices.some(x=>x.id===choiceId))act1LearningFail('invalid tier choice');choices[tierId]=choiceId;}
  for(const t of def.tiers)if(a.rank>t.rank&&!Object.hasOwn(choices,t.id))act1LearningFail('rank exceeds unresolved tier');
  spent+=Math.max(0,a.rank-1);abilities[def.id]={unlocked:testing||a.unlocked,rank:testing?Math.max(1,a.rank):a.rank,masteryXP:a.masteryXP,lastCastSerial:a.lastCastSerial,casts,tierChoices:choices};
 }
 if(spent>raw.earnedLevel-1)act1LearningFail('spent more character skill points than earned');
 const assigned=act1LearningOrdered(raw.assigned,ids,'assigned skills');if(assigned.some(id=>!abilities[id].unlocked))act1LearningFail('locked skill assignment');
 const surveyed=act1LearningOrdered(raw.surveyed,m.survey.anchors.map(a=>a.id),'survey marks');
 for(const id of surveyed){const a=m.survey.anchors.find(a=>a.id===id);if(!visited.includes(a.zone))act1LearningFail('survey zone not reached');}
 const towns=act1LearningOrdered(raw.hearthcrossTalks,m.hearthcrossIntroductions.map(a=>a.id),'Hearthcross introductions'),services=act1LearningOrdered(raw.cityTalks,m.cityServices.map(a=>a.id),'city introductions');
 if(towns.length&&!visited.includes('hearthcross')||services.length&&!visited.includes('lanternreach'))act1LearningFail('introduction zone not reached');
 const claims=act1LearningOrdered(raw.claims,[m.survey.claimId],'learning claims');
 if(claims.length&&(surveyed.length!==m.survey.anchors.length||!visited.includes('lanternreach')))act1LearningFail('unearned survey claim');
 return {schema:ACT1_LEARNING_SCHEMA,revision:m.revision,registrySHA256:m.registrySHA256,hero:raw.hero,zone:raw.zone,visited,moved:raw.moved,firstBasicHit:hit,firstDefeat:mob,earnedLevel:raw.earnedLevel,abilities,assigned,surveyed,hearthcrossTalks:towns,cityTalks:services,claims};
}
function assertProgressionMonotonic(m,prior,next){
 const a=validateProgressionSnapshot(m,prior),b=validateProgressionSnapshot(m,next);if(!a)return true;if(!b||a.hero!==b.hero)act1LearningFail('newer hero progress exists');
 for(const field of ['visited','assigned','surveyed','hearthcrossTalks','cityTalks','claims'])if(a[field].some(v=>!b[field].includes(v)))act1LearningFail('newer '+field+' exists');
 if(a.moved&&!b.moved||a.firstDefeat&&a.firstDefeat!==b.firstDefeat||a.firstBasicHit&&a.firstBasicHit!==b.firstBasicHit||a.earnedLevel>b.earnedLevel)act1LearningFail('newer tutorial or character level exists');
 for(const id of Object.keys(a.abilities)){
  const p=a.abilities[id],q=b.abilities[id];
  if(!q||p.unlocked&&!q.unlocked||p.rank>q.rank||p.masteryXP>q.masteryXP||p.lastCastSerial>q.lastCastSerial)act1LearningFail('newer skill progress exists');
  for(const [tier,choice] of Object.entries(p.tierChoices))if(q.tierChoices[tier]!==choice)act1LearningFail('tier choice cannot be replaced');
  for(const cast of p.casts){const n=q.casts.find(v=>v.serial===cast.serial);if(n&&cast.hit&&!n.hit)act1LearningFail('cast mastery replay');}
 }
 return true;
}
function makeAct1Progression(m,raw=null,host={}){
 if(!m||m.schema!=='swyrl-act-i-learning-manifest-v1'||!['R01','R02','R03','R04','R05','R06'].includes(m.revision)||!m.registrySHA256)act1LearningFail('invalid manifest');
 const zones=act1LearningZones(m),providedHero=host.hero||raw?.hero,hero=providedHero,zone=host.zone||raw?.zone||zones[0];
 if(!Object.hasOwn(m.skills,hero)||!zones.includes(zone))act1LearningFail('missing trusted hero/zone');
 const defs=act1LearningSkills(m,hero),ids=defs.map(d=>d.id),legacyDefeated=Array.isArray(host.defeated)?[...new Set(host.defeated.filter(id=>Object.hasOwn(m.mobs,id)))]:[];
 let state=validateProgressionSnapshot(m,raw);
 if(state&&state.hero!==hero)act1LearningFail('wrong profile hero');
 if(state&&Array.isArray(host.defeated)&&state.firstDefeat&&!legacyDefeated.includes(state.firstDefeat))act1LearningFail('saved skill unlock absent from confirmed defeat ledger');
 const earned=act1LearningInt(host.level,1,m.masteryPolicy.maxCharacterLevel)?host.level:1;
 if(!state){
  state={schema:ACT1_LEARNING_SCHEMA,revision:m.revision,registrySHA256:m.registrySHA256,hero,zone,visited:zones.slice(0,zones.indexOf(zone)+1),moved:false,firstBasicHit:null,firstDefeat:null,earnedLevel:earned,abilities:Object.fromEntries(ids.map(id=>[id,act1LearningSkillRecord(act1LearningTestingUnlock(m))])),assigned:[],surveyed:[],hearthcrossTalks:[],cityTalks:[],claims:[]};
 }else{
  if(act1LearningInt(host.level,1,m.masteryPolicy.maxCharacterLevel)&&state.earnedLevel>host.level)act1LearningFail('learning points exceed saved profile level');
  state.zone=zone;if(!state.visited.includes(zone))state.visited=[...new Set([...state.visited,...zones.slice(0,zones.indexOf(zone)+1)])];state.earnedLevel=Math.max(state.earnedLevel,earned);
 }
 // A real R05 defeat is valid unlock evidence without re-awarding combat XP/gold or fabricating casts.
 if(!state.firstDefeat&&legacyDefeated.length){state.firstDefeat=legacyDefeated[0];for(const d of defs){const a=state.abilities[d.id];if(!a.unlocked){a.unlocked=true;a.rank=1;}}const i=zones.indexOf(m.mobs[state.firstDefeat].zone);state.visited=[...new Set([...state.visited,...zones.slice(0,i+1)])];}
 state=validateProgressionSnapshot(m,state);
 const snapshot=()=>act1LearningClone(state);
 const points=st=>({earned:st.earnedLevel-1,spent:Object.values(st.abilities).reduce((n,a)=>n+Math.max(0,a.rank-1),0)});
 function skill(id=defs[0].id,st=state){
  const def=act1LearningDef(m,hero,id),a=st.abilities[id];if(!def||!a)return null;const p=points(st),available=p.earned-p.spent,nextRank=a.rank>0&&a.rank<def.maxRank?a.rank+1:null,nextThreshold=nextRank?def.masteryThresholds[nextRank-1]:null;
  const tiers=def.tiers.map(t=>({id:t.id,rank:t.rank,available:a.unlocked&&a.rank>=t.rank,choiceId:a.tierChoices[t.id]||null,choices:act1LearningClone(t.choices)}));
  const awaitingTier=tiers.find(t=>t.available&&!t.choiceId&&a.rank>=t.rank)||null;
  const modifiers={damageBonus:Math.max(0,a.rank-1)*(def.rankModifiers?.damagePerRank||0),rangeBonus:Math.max(0,a.rank-1)*(def.rankModifiers?.rangePerRank||0),radiusBonus:0,guardBonus:Math.max(0,a.rank-1)*(def.rankModifiers?.guardPerRank||0),durationBonus:0,cooldownFactor:1,costDelta:0};
  for(const tier of tiers){const choice=tier.choices.find(c=>c.id===tier.choiceId);for(const [k,v] of Object.entries(choice?.modifiers||{}))if(Object.hasOwn(modifiers,k)&&Number.isFinite(v))modifiers[k]=k==='cooldownFactor'?modifiers[k]*v:modifiers[k]+v;}
  modifiers.cooldownFactor=Math.max(.25,Math.min(3,modifiers.cooldownFactor));
  const unlockedEffects=(def.milestones||[]).filter(t=>a.rank>=t.rank).map(t=>t.effectId);
  return {id:def.id,label:def.label,summary:def.summary,resource:def.resource,classLabel:def.classLabel,unlocked:a.unlocked,rank:a.rank,masteryXP:a.masteryXP,nextRank,nextThreshold,pointsEarned:p.earned,pointsSpent:p.spent,pointsAvailable:available,canUpgrade:!!(a.unlocked&&nextRank&&a.masteryXP>=nextThreshold&&available>0&&!awaitingTier),awaitingTier:awaitingTier?.id||null,upgradeCommand:{type:'skill-upgrade',skillId:def.id,expectedRank:a.rank},choices:tiers,unlockedEffects,modifiers,castSerial:a.lastCastSerial,assigned:st.assigned.includes(id)};
 }
 const nextCastId=(id=defs[0].id)=>state.abilities[id]?.unlocked&&state.abilities[id].lastCastSerial<1000000?id+':'+(state.abilities[id].lastCastSerial+1):null;
 function canRead(anchor,ctx={}){
  if(!anchor||ctx.zone!==anchor.zone||!Array.isArray(ctx.position)||ctx.position.length!==3||!ctx.position.every(Number.isFinite)||Math.hypot(ctx.position[0]-anchor.position[0],ctx.position[2]-anchor.position[2])>m.interaction.range||Math.abs(ctx.position[1]-anchor.position[1])>m.interaction.verticalTolerance)return false;
  const approach=anchor.verifiedApproach||anchor.position;if(Math.hypot(ctx.position[0]-approach[0],ctx.position[2]-approach[2])>1.55)return false;
  return typeof ctx.lineOfSight==='function'?ctx.lineOfSight(anchor)===true:ctx.lineOfSight===true;
 }
 const interactions=[...m.survey.anchors,...m.cityServices];
 function nearby(ctx={}){const a=interactions.filter(n=>canRead(n,ctx)).sort((a,b)=>Math.hypot(ctx.position[0]-a.position[0],ctx.position[2]-a.position[2])-Math.hypot(ctx.position[0]-b.position[0],ctx.position[2]-b.position[2]))[0];return a?act1LearningClone(a):null;}
 const add=(a,v)=>{if(!a.includes(v))a.push(v);};
 const result=(ok,changed,reason,effects=[])=>({ok,changed,reason,state:snapshot(),effects:act1LearningClone(effects)});
 function apply(event,ctx={}){
  if(!event||typeof event.type!=='string'||ctx.trusted!==true||ctx.hero&&ctx.hero!==hero||!zones.includes(ctx.zone))return result(false,false,'Untrusted or invalid event.');
  const kind=event.type,draft=snapshot(),effects=[];
  if(kind!=='enter-zone'&&ctx.zone!==state.zone)return result(false,false,'Wrong current zone.');
  const fail=reason=>result(false,false,reason);
  const mobId=event.mobId,id=event.skillId,record=draft.abilities[id],def=act1LearningDef(m,hero,id);
  function knownCast(){if(!record||typeof event.castId!=='string'||!event.castId.startsWith(id+':'))return null;const serial=Number(event.castId.slice(id.length+1));return act1LearningInt(serial,1,1000000)&&event.castId===id+':'+serial?serial:null;}
  switch(kind){
   case 'move':if(!Number.isFinite(event.distance)||event.distance<.8||event.distance>8)return fail('Move evidence must be accepted travel, not input alone.');if(ctx.zone===zones[0])draft.moved=true;break;
   case 'basic-hit':if(!act1LearningKnown(m,ctx.zone,mobId)||!act1LearningHostile(m,ctx.zone))return fail('Wrong or unknown basic-hit target.');if(!draft.firstBasicHit)draft.firstBasicHit=mobId;break;
   case 'defeat':if(!act1LearningKnown(m,ctx.zone,mobId)||!act1LearningHostile(m,ctx.zone))return fail('Wrong or unknown defeat target.');
    if(!draft.firstDefeat){draft.firstDefeat=mobId;for(const sk of defs){const rec=draft.abilities[sk.id];if(!rec.unlocked){rec.unlocked=true;rec.rank=1;effects.push({type:'skill-unlocked',skillId:sk.id});}}}break;
   case 'skill-cast':{if(!record?.unlocked||!act1LearningHostile(m,ctx.zone))return fail('Skill locked or safe zone.');const serial=knownCast();if(!serial)return fail('Invalid accepted cast ID.');if(serial<=record.lastCastSerial)break;if(serial!==record.lastCastSerial+1)return fail('Cast sequence gap.');
    record.lastCastSerial=serial;record.casts.push({serial,hit:false});record.casts=record.casts.slice(-8);break;}
   case 'skill-hit':{if(!record?.unlocked||!['damage',undefined].includes(def.masteryEvidence)||!act1LearningKnown(m,ctx.zone,mobId)||!act1LearningHostile(m,ctx.zone))return fail('Skill locked or unknown hit target.');const serial=knownCast();if(!serial||serial>record.lastCastSerial)return fail('No accepted cast for hit.');const c=record.casts.find(x=>x.serial===serial);if(!c||c.hit)break;c.hit=true;record.masteryXP=Math.min(1000000,record.masteryXP+m.masteryPolicy.xpPerSuccessfulCast);effects.push({type:'skill-mastery',skillId:id,xp:m.masteryPolicy.xpPerSuccessfulCast,total:record.masteryXP});break;}
   case 'skill-use':{
    if(m.revision==='R01'||!record?.unlocked||!act1LearningHostile(m,ctx.zone)||ctx.hostileNearby!==true)return fail('No confirmed combat utility use.');
    const serial=knownCast();if(!serial||serial>record.lastCastSerial)return fail('No accepted utility cast.');
    const valid=def.masteryEvidence==='distance'&&event.evidence==='distance'&&Number.isFinite(event.amount)&&event.amount>=.8&&event.amount<=8||def.masteryEvidence==='prevented'&&event.evidence==='prevented'&&Number.isFinite(event.amount)&&event.amount>=1&&event.amount<=100;
    if(!valid)return fail('No actual movement or damage prevention.');const c=record.casts.find(x=>x.serial===serial);if(!c||c.hit)break;c.hit=true;record.masteryXP=Math.min(1000000,record.masteryXP+m.masteryPolicy.xpPerSuccessfulCast);effects.push({type:'skill-mastery',skillId:id,xp:m.masteryPolicy.xpPerSuccessfulCast,total:record.masteryXP});break;
   }
   case 'skill-assigned':if(!record?.unlocked)return fail('Skill is locked.');add(draft.assigned,id);break;
   case 'level-up':if(!act1LearningInt(event.level,1,m.masteryPolicy.maxCharacterLevel)||ctx.level!==event.level)return fail('Missing authoritative character level.');if(event.level>draft.earnedLevel){effects.push({type:'skill-points-earned',points:event.level-draft.earnedLevel,level:event.level});draft.earnedLevel=event.level;}break;
   case 'skill-upgrade':{if(!record?.unlocked)return fail('Skill is locked.');if(!act1LearningInt(event.expectedRank,1,def.maxRank))return fail('Missing expected skill rank.');if(event.expectedRank<record.rank)break;if(event.expectedRank!==record.rank)return fail('Skill rank changed.');const before=skill(id,draft);if(!before.canUpgrade)return fail(before.awaitingTier?'Choose a tier advancement before the next rank.':before.nextRank===null?'Skill is already at the current rank cap.':before.pointsAvailable<1?'No available character skill point.':'More skill mastery XP needed.');
    record.rank++;const after=skill(id,draft),newEffects=after.unlockedEffects.filter(e=>!before.unlockedEffects.includes(e));effects.push({type:'skill-upgraded',skillId:id,rank:record.rank,unlockedEffects:newEffects});break;}
   case 'advance-skill':{if(!record?.unlocked)return fail('Skill is locked.');const tier=def.tiers.find(t=>t.id===event.tierId);if(!tier||record.rank<tier.rank||!tier.choices.some(c=>c.id===event.choiceId))return fail('Tier or choice is not available.');if(Object.hasOwn(record.tierChoices,tier.id)){if(record.tierChoices[tier.id]!==event.choiceId)return fail('Tier choice is permanent.');break;}record.tierChoices[tier.id]=event.choiceId;effects.push({type:'skill-advanced',skillId:id,tierId:tier.id,choiceId:event.choiceId});break;}
   case 'enter-zone':{const a=zones.indexOf(event.from),b=zones.indexOf(event.to);if(event.to!==ctx.zone||a<0||b<0||Math.abs(a-b)!==1)return fail('Invalid adjacent route transition.');
    if(state.zone===event.to&&state.visited.includes(event.to))break;if(state.zone!==event.from)return fail('Previous area mismatch.');draft.zone=event.to;add(draft.visited,event.to);break;}
   case 'inspect':{const anchor=m.survey.anchors.find(a=>a.id===event.anchorId);if(!canRead(anchor,ctx))return fail('Approach the road landmark first.');add(draft.surveyed,anchor.id);break;}
   case 'talk':{const old=m.hearthcrossIntroductions.find(a=>a.id===event.anchorId),service=m.cityServices.find(a=>a.id===event.anchorId),anchor=old||service;if(!canRead(anchor,ctx))return fail('Approach the local first.');add(old?draft.hearthcrossTalks:draft.cityTalks,anchor.id);break;}
   case 'claim':{const anchor=m.cityServices.find(a=>a.id===m.survey.claimAnchor);if(event.anchorId!==m.survey.claimAnchor||!canRead(anchor,ctx))return fail('Return to the Riftkeeper first.');if(draft.surveyed.length!==m.survey.anchors.length)return fail('The road survey is incomplete.');if(!draft.claims.includes(m.survey.claimId)){add(draft.claims,m.survey.claimId);effects.push({type:'quest-reward',source:'act1-learning',claimId:m.survey.claimId,xp:m.survey.reward.xp,gold:m.survey.reward.gold});}break;}
   default:return fail('Unknown learning event.');
  }
  // Canonical serialization and monotonic check, then commit this reducer only. Host commits stats and this state atomically.
  const next=validateProgressionSnapshot(m,draft);assertProgressionMonotonic(m,state,next);const changed=JSON.stringify(next)!==JSON.stringify(state);state=next;return result(true,changed,changed?'Updated.':'Already recorded.',changed?effects:[]);
 }
 function dialogue(anchorId,ctx={}){
  const a=interactions.find(n=>n.id===anchorId);if(!canRead(a,ctx))return {ok:false,reason:'Approach the landmark or local first.',speaker:null,text:'',actions:[]};
  const actions=[];let text=a.text;
  if(a.kind==='survey'){if(state.surveyed.includes(a.id))text+=' You already marked this place.';else actions.push({label:'Record this waymark',command:{type:'inspect',anchorId:a.id}});}
  else if(a.kind==='service'){
   if(!state.cityTalks.includes(a.id))actions.push({label:'Remember this service',command:{type:'talk',anchorId:a.id}});
   if(a.id===m.survey.claimAnchor){if(state.claims.includes(m.survey.claimId))text+=' Your road notes are safely recorded.';else if(state.surveyed.length===m.survey.anchors.length){text+=' Your waymarks will help other travelers. Let me record the survey.';actions.push({label:'Turn in A Record of the Road (+5 XP, +2 gold)',command:{type:'claim',anchorId:a.id}});}else if(state.surveyed.length)text+=' If you collect the remaining optional waymarks, bring the notes back here.';}
  }
  return {ok:true,speaker:a.name||a.label,text,actions,anchorId:a.id};
 }
 function view(ctx={}){
  const z=ctx.zone&&zones.includes(ctx.zone)?ctx.zone:state.zone,a=m.zones.find(x=>x.id===z),vr=ctx.controls==='vr'||ctx.controls?.mode==='vr',skillInfo=skill(),s=state.abilities[skillInfo.id];let title='The road ahead',text='',objective='';
  const skillHint=vr?'Open Skills, assign the skill to a right-stick direction, select it and cast with your normal skill input.':'Select the unlocked skill from your skills controls and cast it at a nearby foe.';
  if(act1LearningTestingUnlock(m)&&!a.safe&&!state.firstDefeat){title='Class skill testing';text='Every class skill is available from the start. '+skillHint+' Basic attacks cost no mana; skills have normal mana costs and cooldowns.';objective='Test any class skill on the first foe.';}
  else if(z==='sable-hollow'&&!state.moved&&!state.firstDefeat){title='Your first steps';text=vr?'Use your left stick to move along the ruined road.':'Move down the ruined road with your movement controls.';objective='Move toward the first Ash Rat.';}
  else if(z==='sable-hollow'&&!state.firstDefeat){title='Learn your basic attack';text='Approach the first Ash Rat and land a basic strike. Basic attacks do not cost mana.';objective='Defeat one foe to learn your first class skill.';}
  else if(!a.safe&&skillInfo.unlocked&&vr&&!skillInfo.assigned&&!s.lastCastSerial){title=skillInfo.label+' unlocked';text=skillInfo.summary+' '+skillHint;objective='Assign and try your first class skill.';}
  else if(!a.safe&&skillInfo.unlocked&&!s.lastCastSerial){title=skillInfo.label+' unlocked';text=skillInfo.summary+' '+skillHint+' Class skills spend mana and have a cooldown.';objective='Try your unlocked class skill on a real foe.';}
  else if(!a.safe&&skillInfo.unlocked&&s.masteryXP===0){title='Practice '+skillInfo.label;text='Use the skill on an enemy within reach. Only a successful hit earns skill mastery XP; wait for the cooldown and watch your mana.';objective='Land one actual skill hit.';}
  else {
   const notes={
    'sable-hollow':['Leave the Hollow','Follow the weathered road to Alder Pass. The starter lessons are optional.','Reach the onward gate.'],
    'alder-pass':['Practice in Alder Pass','The rats are easy practice; a hollow hound is farther down the road. Dodge away if it winds up and return to strike.','Follow the road toward Ashwatch Rise.'],
    'ashwatch-rise':['The first refuge','The watch road climbs to Hearthcross. Leave enemies behind when you enter the town.','Reach the South Watch Gate.'],
    'hearthcross':['Hearthcross refuge','Speak with Iven Quill for supplies or Captain Maera Voss for the easy harvest-road job. Both are optional.','Rest and travel through the North Harvest Gate when ready.'],
    'ashgrain-fields':['The harvest road','Follow the harvested fields toward the mills. The Captain’s optional rats are on this road; you can also record a waymark.','Reach the Millrace boundary.'],
    'millrace-outworks':['Old mill roads','At Three Lantern Fork, the Mill Quay and Lantern Ridge routes lead onward. Record the optional fork waymark if you wish.','Find the Last Furrow threshold.'],
    'last-furrow':['The Floodcut Approach','The roads rejoin as you continue toward Cinderwood. The optional road survey has one more waymark here.','Reach Cinderwood Verge.'],
    'cinderwood-verge':['Near the city','Keep to the main road through the darker wooded descent. Lanternreach lies beyond the far boundary.','Reach Lanternreach.'],
    'lanternreach':['Welcome to Lanternreach','Visit the existing civic specialists: Bram’s stash, Orvath’s waypoint, Draeven’s forge, Sylvara’s apothecary and the other market specialists. Introductions are available now; service transactions are not yet connected.','Explore the town at your own pace.']
   };[title,text,objective]=notes[z];
  }
  const surveyStatus=state.claims.includes(m.survey.claimId)?'completed':state.surveyed.length===m.survey.anchors.length?'ready':state.surveyed.length?'active':'available';
  const p=points(state);return {zone:z,title,text,objective,skill:skillInfo,skills:defs.map(d=>skill(d.id)),points:{...p,available:p.earned-p.spent},survey:{id:m.survey.id,title:m.survey.title,status:surveyStatus,current:state.surveyed.length,total:m.survey.anchors.length,optional:true,reward:act1LearningClone(m.survey.reward),nextAnchor:m.survey.anchors.find(q=>q.zone===z&&!state.surveyed.includes(q.id))||null},cityIntroductions:{current:state.cityTalks.length,total:m.cityServices.length},hearthcrossObjectives:Array.isArray(ctx.hearthcrossObjectives)?act1LearningClone(ctx.hearthcrossObjectives):[],visited:state.visited.slice()};
 }
 return {snapshot,apply,view,skill,catalog:()=>defs.map(d=>skill(d.id)),nextCastId,nearby,dialogue};
}
if(typeof module!=='undefined'&&module.exports)module.exports={makeAct1Progression,validateProgressionSnapshot,assertProgressionMonotonic};
