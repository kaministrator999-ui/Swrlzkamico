'use strict';
const fs=require('fs'),path=require('node:path'),assert=require('node:assert/strict'),vm=require('node:vm');
const root=path.resolve(process.argv[2],'overlay'),base=path.resolve(process.argv[3]||'.deploy/engine-runtime/payload','overlay'),e=fs.readFileSync(root+'/swrlz-engine-v11.552.js','utf8'),h=fs.readFileSync(root+'/modeler.html','utf8');
const extract=s=>s.slice(s.indexOf('const efLanternreach={'),s.indexOf('async function efLanternreachPreload'));
const names='[efLanternreachRefs,efLanternreachGuardianRefs,efLanternreachB09Refs,efLanternreachAeloriaRefs,efLanternreachNyxRefs,efLanternreachNyxB11Refs,efLanternreachAeloriaB11Refs]';
const api=vm.runInNewContext(extract(e)+'\n({old:'+names+',civic:efCivicRefs,refs:efLanternreachReferenceSet,validate:efLanternreachValidateReference,actor:efLanternreachActorReference,instance:efLanternreach})');
const old=vm.runInNewContext(extract(fs.readFileSync(base+'/swrlz-engine-v11.552.js','utf8'))+'\n'+names);
assert.deepEqual(JSON.parse(JSON.stringify(api.old)),JSON.parse(JSON.stringify(old)));
const role={town:'lanternreach-town',character:'emberfall-player',guardian:'lanternreach-guardian',npc:'lanternreach-civic-resident'};
const make=(r,assets)=>assets.map(asset=>({nativeAsset:{...r,asset},role:role[asset]}));
const oldVariants=['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09','nyx-b11','aeloria-b11'];
api.old.forEach((r,i)=>assert.equal(api.refs(make(r,[...['town','character'],...([1,2].includes(i)?['guardian']:[])])),oldVariants[i]));
for(const [variant,pin] of Object.entries(api.civic)){
 const refs=make(pin,['town','character','npc']);assert.equal(api.refs(refs),variant);
 assert(refs.every(d=>api.validate(d.nativeAsset)));
 const [town,character,npc]=refs;assert.throws(()=>api.refs([town,character]));assert.throws(()=>api.refs([town,npc,npc]));assert.throws(()=>api.refs([town,character,{...npc,role:'emberfall-player'}]));assert.throws(()=>api.refs([town,character,{...npc,nativeAsset:{...npc.nativeAsset,npcHash:'wrong'}}]));assert.throws(()=>api.refs([town,character,{...npc,nativeAsset:{...npc.nativeAsset,npcSize:1}}]));assert.throws(()=>api.refs([town,character,{...npc,nativeAsset:{...npc.nativeAsset,extra:'no'}}]));assert.throws(()=>api.refs([town,make(api.old[5],['character'])[0],npc]));
 assert.equal(pin.character,variant.startsWith('nyx')?api.old[4].character:api.old[3].character);
 assert.equal(pin.archive,variant.includes('b11')?api.old[5].archive:api.old[4].archive);
 assert.equal(pin.npcSize,19797187);assert.equal(pin.npcHash,'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da');
 const obj={userData:{role:role.npc}};api.instance.prepared={variant,resident:{root:obj}};assert.equal(api.actor(obj).asset,'npc');
}
const mover=vm.runInNewContext(e.slice(e.indexOf('function efGuardianMove('),e.indexOf('function efGuardianPlacement('))+'\nefGuardianMove');
class P{constructor(x,y,z){Object.assign(this,{x,y,z})}clone(){return new P(this.x,this.y,this.z)}}
const collision={radius:.45,move:(p,x,z)=>new P(p.x+x,p.y,p.z+z)},npc=new P(3,0,0);
assert(Math.hypot(mover(collision,new P(0,0,0),5,0,npc,.55).x-3)>=1-1e-6);
assert(Math.hypot(mover(collision,new P(0,0,0),5,0,npc).x-3)>=1.35-1e-6);
assert(h.includes('id="ef627IncludeCivic" type="checkbox"'));assert(!h.includes('id="ef627IncludeCivic" type="checkbox" checked'));assert(h.includes('Rellan-Pike-R06-Civic-Idle.swyrl.json'));assert(h.includes('"size":19797187'));assert(e.includes('residentIdle?.advance(dt)'));assert(e.includes("s.lanternreach?.resident)return false;"));assert(e.includes('ef627CivicClose'));assert(fs.readFileSync(root+'/index.html').equals(Buffer.from(h)));
console.log('PASS seven legacy pin sets exact, four strict civic pin sets, authored reference roles, movement capsule defaults and resident radius, optional selector');
