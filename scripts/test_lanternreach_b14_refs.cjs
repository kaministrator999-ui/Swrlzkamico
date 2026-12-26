'use strict';
// Static/VM regression for the additive B14 source patch. No owner Drive IDs or asset bytes in this test.
// Optional local PRIVATE archive path verifies exact bounded production-style extraction.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [baselineDir,candidateDir,privateArchive]=process.argv.slice(2);
assert(baselineDir&&candidateDir,'usage: node test_lanternreach_bridge_refs.cjs baseline-overlay candidate-overlay [private-B14.zip]');
const source=dir=>({e:fs.readFileSync(path.join(dir,'swrlz-engine-v11.552.js'),'utf8'),h:fs.readFileSync(path.join(dir,'modeler.html'),'utf8')});
const b=source(baselineDir),c=source(candidateDir),sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const pin={name:'Act-I-Lanternreach-B14-Cinderwood-Arrival-R03.zip',size:39729863,sha256:'7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0',mapSize:108404194,mapSha256:'97a450d9d3a79a1ef52f9341d09b9264c41d9408a12c22a5fb191225045efb81',member:'Act-I-Lanternreach-B14-R03.json',collisionHash:'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715'};
const refs=['efLanternreachRefs','efLanternreachGuardianRefs','efLanternreachB09Refs','efLanternreachAeloriaRefs','efLanternreachNyxRefs','efLanternreachNyxB11Refs','efLanternreachAeloriaB11Refs'];
function loadRefs(code,extended){
  const start=code.indexOf('const efLanternreach={'),end=code.indexOf('async function efLanternreachPreload',start);
  assert(start>=0&&end>start);
  const names=[...refs,...(extended?['efLanternreachNyxB14Refs','efLanternreachAeloriaB14Refs']:[])];
  const body=code.slice(start,end)+'\n;globalThis.result={refs:['+names.join(',')+'],own:efLanternreachOwnReference,validate:efLanternreachValidateReference,referenceSet:efLanternreachReferenceSet,actor:efLanternreachActorReference,config:efLanternreach'+(extended?',template:efLanternreachSoloTemplate':'')+'};';
  const ctx=vm.createContext({});vm.runInContext(body,ctx);return ctx.result;
}
const B=loadRefs(b.e,false),C=loadRefs(c.e,true);
const plain=data=>JSON.parse(JSON.stringify(data));
assert.deepEqual(plain(C.refs.slice(0,7)),plain(B.refs),'v1-v7 changed');
if(b.e.includes('const efCivicRefs=')){
 const extract=e=>e.slice(e.indexOf('const efCivicPin='),e.indexOf('function efCivicVariant'));
 assert.equal(extract(c.e),extract(b.e),'civic pin definitions changed');
}
const roles={town:'lanternreach-town',character:'emberfall-player',guardian:'lanternreach-guardian'};
const oldVariants=['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09','nyx-b11','aeloria-b11'];
const records=(r,assets)=>assets.map(asset=>({role:roles[asset],nativeAsset:{...r,asset}}));
for(const [i,r] of C.refs.slice(0,7).entries()){
 const assets=(i===1||i===2)?['town','character','guardian']:['town','character'];
 assert.equal(C.referenceSet(records(r,assets)),oldVariants[i]);
}
for(const [i,hero] of ['nyx','aeloria'].entries()){
 const r=C.refs[7+i];
 assert.equal(r.schema,'swyrl-lanternreach-assets-v'+(14+i));
 assert.deepEqual([r.archive,r.archiveSize,r.sha256,r.town,r.townSize,r.townHash,r.collisionHash],[pin.name,pin.size,pin.sha256,pin.member,pin.mapSize,pin.mapSha256,pin.collisionHash]);
 assert(C.own(r));assert(C.validate({...r,asset:'town'}));assert(C.validate({...r,asset:'character'}));assert(!C.validate({...r,asset:'npc'}));assert(!C.validate({...r,asset:'town',unexpected:true}));
 for(const k of ['archive','sha256','archiveSize','town','townHash','townSize','character','characterHash','collisionHash'])assert(!C.validate({...r,asset:'town',[k]:'altered'}),k);
 const R=records(r,['town','character']);assert.equal(C.referenceSet(R),hero+'-b14');
 assert.throws(()=>C.referenceSet([R[0],R[0]]));assert.throws(()=>C.referenceSet([{...R[0],role:'other'},R[1]]));assert.throws(()=>C.referenceSet([R[0],records(C.refs[7+(1-i)],['character'])[0]]));
 C.config.prepared={variant:hero+'-b14',town:{root:{userData:{role:'lanternreach-town'}}},hero:{root:{userData:{role:'emberfall-player'}}}};
 let expected=C.actor(C.config.prepared.town.root);assert.deepEqual(plain(expected),plain({...r,asset:'town'}));
 assert.equal(C.template(hero,'b14'),'emberfall-lanternreach-'+hero+'-b14');
 assert.equal(C.template(hero,'b11'),'emberfall-lanternreach-'+hero+'-b11');
 assert.equal(C.template(hero,'b09'),hero==='nyx'?'emberfall-lanternreach-nyx-b09':'emberfall-lanternreach-aeloria-movement-b09');
}
for(const i of [8,9,10,11,12,13])assert(!C.own({schema:'swyrl-lanternreach-assets-v'+i}));assert.throws(()=>C.template('nyx','b13'));assert.throws(()=>C.template('nyx','bad'));assert.throws(()=>C.template('bad','b14'));
// Old map provider bodies unchanged. New gate independently checks exact lengths/counts.
function providerBody(h,key,next){const i=h.indexOf(key+':async(onProgress)=>{'),end=h.indexOf(next+':async(',i);assert(i>=0&&end>i);return h.slice(i,end)}
assert.equal(providerBody(c.h,'loadB09Town','loadB11Town'),providerBody(b.h,'loadB09Town','loadB11Town'));
assert.equal(providerBody(c.h,'loadB11Town','loadB14Town'),providerBody(b.h,'loadB11Town','loadMenuStage'));
const loader=providerBody(c.h,'loadB14Town','loadMenuStage');assert(loader.includes('model.parts?.length!==1213')&&loader.includes('!==880291')&&loader.includes("throw Error('Invalid B14 native map')"));
assert(c.e.includes("bridgePass&&(townTextures.loaded!==103")&&c.e.includes("roofPass&&(townTextures.loaded!==102"));
assert(c.e.includes("mapPreferenceKey='swyrl.emberfall.town-revision.v1'"));assert(c.e.includes("const key='swyrl.emberfall.character-roster.v1',maxProfiles=12,maxRaw=16000;"));
assert(c.h.includes('id="ef628B14" name="ef628MapChoice" type="radio" value="b14" checked'));assert(c.h.includes('id="ef628B11" name="ef628MapChoice" type="radio" value="b11"'));assert(c.h.includes('id="ef628B09" name="ef628MapChoice" type="radio" value="b09"'));assert(c.h.includes('name="ef626TownRevision" type="radio" value="b14" checked'));
assert.equal(fs.readFileSync(path.join(candidateDir,'index.html'),'utf8'),c.h);
console.log('PASS v1–v7 exact, v14/v15 pin/ref tamper tests, independent B14 gate, explicit B09/B11, default B14, roster key unchanged');
if(privateArchive){
 (async()=>{
  const bytes=fs.readFileSync(privateArchive);
  assert.equal(bytes.length,pin.size);assert.equal(sha(bytes),pin.sha256);
  const ctx=vm.createContext({provider:{findPinnedNative:async requested=>{assert.deepEqual(plain(requested),plain(Object.fromEntries(Object.entries(pin).filter(([k])=>k!=='collisionHash'))));return{id:'private-fixture'}},readArchive:async()=>({bytes:new Uint8Array(bytes),metadata:{size:String(bytes.length),sha256Checksum:pin.sha256}})},epoch:1,connected:()=>true,TextDecoder,Blob,DecompressionStream,crypto:crypto.webcrypto,Uint8Array,DataView});
  const method=loader.slice(loader.indexOf('async'),loader.lastIndexOf(','));
  const load=vm.runInContext('('+method+')',ctx);const model=await load(()=>{});
  assert.equal(model.parts.length,1213);assert.equal(model.parts.reduce((n,p)=>n+(p.topologyMesh?.indices?.length||0)/3,0),880291);
  assert.equal(new Set(model.parts.filter(p=>p.uvPaintPNG).map(p=>p.uvPaintPNG)).size,103);
  assert.equal(model.parts.filter(p=>p.id.startsWith('lanternreach-b14-')).length,13);
  console.log('PASS exact private archive/member extraction; actual B14 1213 parts/880291 triangles/103 texture groups');
 })().catch(e=>{console.error(e);process.exitCode=1});
}

