'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(path.resolve(process.argv[2],'overlay','modeler.html'),'utf8');
const pins=[
 ['loadMenuStage','loadTownMenuStage','Emberfall-Hollow-Sun-Menu-Stage-R02.swyrl.json','Emberfall-Hollow-Sun-Menu-Stage-R01.swyrl.json','2b3d1be03d617b307a02946b093b6efc1e6f71401f512bfe527388478f27950d'],
 ['loadTownMenuStage','loadMenuHeroIntro','Emberfall-Lanternreach-Character-Stage-R03.swyrl.json','Emberfall-Lanternreach-Character-Stage-R02.swyrl.json','0324c27c1e69b83f51b6c808153dc3091c61096817dde0c993e878671d57d8eb']
];
(async()=>{
 for(const [fn,next,preferred,old,digest] of pins){
  const start=html.indexOf('},'+fn+':')+('},'+fn+':').length,end=html.indexOf('},'+next+':',start);assert(start>0&&end>start);
  const source=html.slice(start,end+1).trim(),lookups=[],reads=[];let missing=false,hard=false,wrong=false,auth=true,activePin;
  const provider={findPinnedNative:async(pin,{signal})=>{signal?.throwIfAborted();lookups.push(pin.name);if(hard)throw Error('Drive authorization changed.');if(missing&&pin.name===preferred)throw Error('Required private Drive asset unavailable or revision changed: '+pin.name);activePin=pin;return {id:'synthetic-reference'}},read:async(id,validate,_ignore,{signal})=>{signal?.throwIfAborted();assert.equal(id,'synthetic-reference');assert.equal(validate({schema:'swyrl-model-atelier-v1',parts:[]}),false);reads.push(activePin.name);return {model:{fixtureOnly:true},metadata:{size:activePin.size,sha256Checksum:wrong?'0'.repeat(64):activePin.sha256}}}};
  const ctx={provider,epoch:1,menuCacheValid:()=>auth,window:{},Error,Number,JSON,Set};
  const load=vm.runInNewContext('('+source+')',ctx);
  assert.equal((await load()).fixtureOnly,true);assert.deepEqual(lookups,[preferred]);assert.deepEqual(reads,[preferred]);assert.equal(activePin.sha256,digest);
  lookups.length=reads.length=0;missing=true;await load();assert.deepEqual(lookups,[preferred,old]);assert.deepEqual(reads,[old]);missing=false;
  lookups.length=reads.length=0;hard=true;await assert.rejects(load(),/authorization changed/);assert.deepEqual(lookups,[preferred]);assert.equal(reads.length,0);hard=false;
  lookups.length=reads.length=0;wrong=true;await assert.rejects(load(),/revision or authorization changed/);assert.deepEqual(lookups,[preferred]);assert.deepEqual(reads,[preferred]);wrong=false;
  lookups.length=reads.length=0;auth=false;await assert.rejects(load(),/Connect Google Drive/);assert.equal(lookups.length,0);auth=true;
  const c=new AbortController();c.abort();await assert.rejects(load({signal:c.signal}),e=>e.name==='AbortError');assert.equal(lookups.length,0);
 }
 console.log('PASS exact preferred stage pins, bounded prior fallback only on missing preferred, auth/abort/hash errors fail closed');
})().catch(e=>{console.error(e);process.exitCode=1});
