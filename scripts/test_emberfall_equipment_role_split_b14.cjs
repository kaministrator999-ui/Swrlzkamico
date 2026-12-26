'use strict';
// Pure runtime contract regression. Synthetic metadata/byte stubs only,
// actual owner assets are independently verified in isolated browser QA.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),js=fs.readFileSync(path.join(root,'swrlz-engine-v11.552.js'),'utf8'),html=fs.readFileSync(path.join(root,'modeler.html'),'utf8');
const start=js.indexOf('const efLanternreach={'),end=js.indexOf('async function efLanternreachPreload',start);assert(start>=0&&end>start);
const api=vm.runInNewContext(js.slice(start,end)+'\n({efStarterSpecs,efStarterSpec,efStarterBySchema,efStarterByTemplate,efLanternreachOwnReference,efLanternreachActorReference,efLanternreachValidateReference,efLanternreachReferenceSet,efLanternreachRefs,efLanternreachGuardianRefs,efLanternreachAeloriaRefs,efLanternreachNyxRefs,efLanternreachNyxB11Refs,efLanternreachAeloriaB11Refs,efLanternreachNyxB14Refs,efLanternreachAeloriaB14Refs,efLanternreach})');
const refs=(ref,assets=['town','character'])=>assets.map(asset=>({role:{town:'lanternreach-town',character:'emberfall-player',guardian:'lanternreach-guardian'}[asset],nativeAsset:{...ref,asset}}));
const clone=x=>JSON.parse(JSON.stringify(x));
assert.deepEqual(Object.keys(api.efStarterSpecs),['nyx-b09-starter','aeloria-b09-starter','nyx-b11-starter','aeloria-b11-starter','nyx-b14-starter','aeloria-b14-starter']);
assert.equal(api.efStarterSpec('__proto__'),null);assert.equal(api.efStarterByTemplate('emberfall-lanternreach-unknown'),null);
for(const [i,[variant,spec]] of Object.entries(Object.entries(api.efStarterSpecs))){
 assert.equal(spec.variant,variant);assert.equal(spec.refs.schema,'swyrl-lanternreach-assets-v'+(22+Number(i)));assert.equal(spec.refs.equipmentLoadout,'level-one-starter');
 assert.equal(api.efStarterBySchema(spec.refs.schema).variant,variant);assert.equal(api.efStarterByTemplate(spec.template).variant,variant);
 const records=refs(spec.refs);assert.equal(api.efLanternreachReferenceSet(records),variant);assert(api.efLanternreachOwnReference(records[0].nativeAsset));assert(api.efLanternreachValidateReference(records[1].nativeAsset));
 assert.throws(()=>api.efLanternreachReferenceSet(records.slice(0,1)),/Invalid starter/);
 assert.throws(()=>api.efLanternreachReferenceSet([records[0],records[0]]),/Invalid starter/);
 assert.throws(()=>api.efLanternreachReferenceSet([records[0],{...records[1],role:'lanternreach-guardian'}]),/Invalid starter/);
 assert.throws(()=>api.efLanternreachReferenceSet([records[0],{...records[1],nativeAsset:{...records[1].nativeAsset,characterHash:'wrong'}}]),/Invalid starter/);
 assert.throws(()=>api.efLanternreachReferenceSet([records[0],{...records[1],nativeAsset:{...records[1].nativeAsset,extra:true}}]),/Invalid starter/);
 const town={userData:{role:'lanternreach-town'}},hero={userData:{role:'emberfall-player'}};api.efLanternreach.prepared={variant,town:{root:town},hero:{root:hero}};
 assert.deepEqual(clone(api.efLanternreachActorReference(town)),records[0].nativeAsset);assert.deepEqual(clone(api.efLanternreachActorReference(hero)),records[1].nativeAsset);
}
for(const [expected,ref,assets] of [['legacy',api.efLanternreachRefs],['guardian',api.efLanternreachGuardianRefs,['town','character','guardian']],['aeloria-b09',api.efLanternreachAeloriaRefs],['nyx-b09',api.efLanternreachNyxRefs],['nyx-b11',api.efLanternreachNyxB11Refs],['aeloria-b11',api.efLanternreachAeloriaB11Refs],['nyx-b14',api.efLanternreachNyxB14Refs],['aeloria-b14',api.efLanternreachAeloriaB14Refs]]){
 const r=refs(ref,assets);assert.equal(api.efLanternreachReferenceSet(r),expected);if(expected!=='guardian')assert.throws(()=>api.efLanternreachReferenceSet([r[0],refs(api.efStarterSpecs['nyx-b11-starter'].refs)[1]]),/Invalid/);
}
const pinLine=html.match(/const efGuardianPins=Object\.freeze\((\{[^\n]+\})\);/);assert(pinLine);const pins=JSON.parse(pinLine[1]);assert.deepEqual(Object.keys(pins).sort(),['aeloria','character','guardian','showcase-aeloria','showcase-nyx','starter-aeloria','starter-nyx'].sort());assert.notEqual(pins.character.sha256,pins['showcase-nyx'].sha256);assert.equal(pins.character.sha256,'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e');assert.notEqual(pins.aeloria.sha256,pins['showcase-aeloria'].sha256);
for(const spec of Object.values(api.efStarterSpecs))assert.equal(spec.refs.characterHash,pins[spec.role].sha256);
assert.notEqual(pins['starter-nyx'].sha256,pins['showcase-nyx'].sha256);assert.notEqual(pins['starter-aeloria'].sha256,pins['showcase-aeloria'].sha256);
const loadStart=html.indexOf('loadGuardianCharacter:async(')+'loadGuardianCharacter:'.length,loadEnd=html.indexOf('},loadCollision:',loadStart);assert(loadStart>0&&loadEnd>loadStart);
let calls=[],reads=[],parses=[],fail=false,connected=true,cacheValid=true,epoch=1,activePin=null,wrongHash=false;
const cache={entries:new Map()},provider={
 findPinnedNative:async(pin,{signal})=>{signal?.throwIfAborted();calls.push(pin.name);if(fail)throw Error('Required private Drive asset unavailable or revision changed: '+pin.name);activePin=pin;return{id:'fixture:'+pin.sha256,version:'1',sha256Checksum:pin.sha256}},
 read:async(id,validate,onProgress,{signal,keepBytes})=>{signal?.throwIfAborted();reads.push({name:activePin.name,keepBytes});assert.equal(id,'fixture:'+activePin.sha256);const model={pin:activePin.sha256};assert(validate(model));return {model,metadata:{size:activePin.size,version:'1',sha256Checksum:wrongHash?'0'.repeat(64):activePin.sha256},bytes:keepBytes?{byteLength:activePin.size,raw:JSON.stringify(model)}:undefined}},
 parseModel:(raw,validate)=>{parses.push(raw);const model=JSON.parse(raw);assert(validate(model));return model}
};
const context={efGuardianPins:pins,provider,connected:()=>connected,menuCacheValid:()=>cacheValid,ef630MenuPreviewCache:cache,epoch,validateGuardian:(d,pin)=>d.pin===pin.sha256,TextDecoder:class{decode(b){return b.raw}},Number,Object,JSON,Error};
const load=vm.runInNewContext('('+html.slice(loadStart,loadEnd+1).trim()+')',context);
(async()=>{
 const preview={preview:true};
 await assert.rejects(load('starter-nyx',undefined,preview),/cannot be interchanged/);
 await assert.rejects(load('showcase-nyx'),/cannot be interchanged/);
 await assert.rejects(load('character',undefined,preview),/cannot be interchanged/);
 assert.equal(calls.length,0);
 assert.equal((await load('showcase-nyx',undefined,preview)).pin,pins['showcase-nyx'].sha256);
 assert.equal((await load('showcase-nyx',undefined,preview)).pin,pins['showcase-nyx'].sha256);
 assert.equal(reads.length,1);assert.equal(parses.length,1);
 assert.equal((await load('showcase-aeloria',undefined,preview)).pin,pins['showcase-aeloria'].sha256);assert.equal(cache.entries.size,2);
 assert.deepEqual([...cache.entries.keys()],['showcase-nyx:'+pins['showcase-nyx'].sha256,'showcase-aeloria:'+pins['showcase-aeloria'].sha256]);
 assert.equal((await load('starter-nyx')).pin,pins['starter-nyx'].sha256);assert.equal((await load('starter-aeloria')).pin,pins['starter-aeloria'].sha256);
 assert.equal((await load('character')).pin,pins.character.sha256);assert.equal((await load('aeloria')).pin,pins.aeloria.sha256);
 assert.equal(parses.length,1);assert(reads.slice(2).every(x=>x.keepBytes===false));assert.equal(cache.entries.size,2);
 fail=true;const before=calls.length;await assert.rejects(load('starter-aeloria'),/Required private Drive asset unavailable/);assert.equal(calls.length,before+1);assert.equal(calls.at(-1),pins['starter-aeloria'].name);fail=false;
 wrongHash=true;await assert.rejects(load('starter-nyx'),/Unexpected guardian asset revision/);assert.equal(calls.at(-1),pins['starter-nyx'].name);wrongHash=false;
 connected=false;cacheValid=false;await assert.rejects(load('starter-nyx'),/Connect Google Drive/);await assert.rejects(load('showcase-nyx',undefined,preview),/Connect Google Drive/);connected=true;cacheValid=true;
 cacheValid=false;const closedCalls=calls.length;await assert.rejects(load('showcase-nyx',undefined,preview),/Open the authorized character preview/);assert.equal(calls.length,closedCalls);assert.equal(parses.length,1);cacheValid=true;
 assert(js.includes("const map=selectedMap(),starter=efStarterSpec(selectedProfile.hero+'-'+map+'-starter')")&&js.includes('busy=true;visual.close();')&&!js.includes('busy=true;visual.close({keepCache:true})'));
 assert(js.includes("provider.loadGuardianCharacter(starter?.role||(aeloriaTest?'aeloria':'character'),onProgress)"));
 assert(js.includes("menu_dragon_ground_idle_r01")&&js.includes("menu_dragon_ground_intro_r03"));
 // Actual menu helper: the new Nyx blade mount is never exposed unless
 // both wrappers validate against the exact new native base and endpoints.
 const va=js.indexOf('function validateIntro(d,key,idle=false){'),vb=js.indexOf('\n async function applyMenuIdle',va),ma=vb+1,mb=js.indexOf(' function cancelIntro(',ma);assert(va>=0&&vb>va&&mb>ma);
 const helpers=js.slice(va,vb)+'\n'+js.slice(ma,mb);
 const base=pins['showcase-nyx'].sha256,neutral={arm:[.3,.1,0],leg:[0,0,0]},bind={arm:[0,0,0],leg:[0,0,0]};
 const wrapper=(clipId,loop,pose=neutral,baseSha256=base)=>({schema:'swyrl-menu-hero-clip-v1',hero:'nyx',baseSha256,clipId,clip:{label:'Fixture',duration:1,loop,timeline:[{time:0,pose},{time:1,pose}]}});
 const idle=wrapper('menu_nyx_shadow_idle',true),introDoc=wrapper('menu_nyx_shadowstep',false);
 function pairCase(which){
  const calls=[];let signal=new AbortController();
  const provider={loadMenuHeroIdle:async()=>{calls.push('idle');return idle;},loadMenuHeroIntro:async()=>{calls.push('intro');if(which==='missing')throw Error('missing paired intro');if(which==='abort')signal.abort();if(which==='base')return wrapper('menu_nyx_shadowstep',false,neutral,'f'.repeat(64));if(which==='endpoint')return wrapper('menu_nyx_shadowstep',false,bind);return introDoc;}};
  const introRig={ids:['arm','leg'],first:bind,originalFirst:bind,base};
  const ctx={window:{SWYRL_ENGINE_LANTERNREACH_ASSETS:provider},introRig,idleCache:new Map(),introCache:new Map(),invalidIdlePairs:new Set(),menuIdleId:null,idleRequests:0,introRequests:0,serial:1,active:true,mode:'select'};
  const fn=vm.runInNewContext(helpers+'\n({applyMenuIdle,inspect:()=>({idleRequests,introRequests,menuIdleId,idleCache:idleCache.size,introCache:introCache.size,invalid:invalidIdlePairs.size,first:introRig.first})})',ctx);
  const d={rigging:{clips:{}}};return {fn,d,calls,signal};
 }
 const ok=pairCase('valid');await ok.fn.applyMenuIdle(ok.d,'nyx',1,ok.signal.signal);assert.deepEqual(ok.calls,['idle','intro']);assert.equal(ok.fn.inspect().menuIdleId,'menu_nyx_shadow_idle');assert.equal(ok.fn.inspect().idleCache,1);assert.equal(ok.fn.inspect().introCache,1);assert.deepEqual(ok.d.rigging.clips.menu_nyx_shadow_idle,idle.clip);
 for(const mode of ['missing','base','endpoint']){const q=pairCase(mode);await assert.rejects(q.fn.applyMenuIdle(q.d,'nyx',1,q.signal.signal),/Corrected Nyx showcase pair unavailable/);assert.equal(q.fn.inspect().idleCache,0);assert.equal(q.fn.inspect().introCache,0);assert.equal(q.fn.inspect().menuIdleId,null);assert.deepEqual(q.d.rigging.clips,{});}
 const aborted=pairCase('abort');await aborted.fn.applyMenuIdle(aborted.d,'nyx',1,aborted.signal.signal);assert.equal(aborted.fn.inspect().idleCache,0);assert.equal(aborted.fn.inspect().introCache,0);assert.deepEqual(aborted.d.rigging.clips,{});
 assert(js.includes("if(reduce.matches){introPhase='reduced-motion';return;}"));
 console.log('PASS independent showcase cache/starter and legacy roles, atomic corrected Nyx trio, immutable v22–27, missing/wrong pin fail closed, level-one menu route');
})().catch(e=>{console.error(e);process.exitCode=1});
