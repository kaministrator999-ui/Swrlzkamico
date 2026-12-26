'use strict';
const fs=require('fs'),path=require('node:path'),assert=require('node:assert/strict'),vm=require('node:vm');
const overlay=path.resolve(process.argv[2],'overlay'),e=fs.readFileSync(path.join(overlay,'swrlz-engine-v11.552.js'),'utf8'),h=fs.readFileSync(path.join(overlay,'modeler.html'),'utf8');
const api=vm.runInNewContext(e.slice(e.indexOf('const efLanternreach={'),e.indexOf('async function efLanternreachPreload'))+'\n({r:[efLanternreachRefs,efLanternreachGuardianRefs,efLanternreachB09Refs,efLanternreachAeloriaRefs,efLanternreachNyxRefs],validate:efLanternreachValidateReference,refs:efLanternreachReferenceSet,actor:efLanternreachActorReference,instance:efLanternreach})');
const role={town:'lanternreach-town',character:'emberfall-player',guardian:'lanternreach-guardian'};
const rec=api.r.map((r,i)=>([1,2].includes(i)?['town','character','guardian']:['town','character']).map(asset=>({nativeAsset:{...r,asset},role:role[asset]})));
for(let i=0;i<5;i++){assert.equal(api.refs(rec[i]),['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09'][i]);assert(rec[i].every(d=>api.validate(d.nativeAsset)));assert.throws(()=>api.refs(rec[i].slice(1)))}
assert.equal(api.r[4].characterHash,api.r[2].characterHash);assert.equal(api.r[4].guardian,undefined);assert.equal(api.r[4].guardianHash,undefined);assert.equal(api.r[4].sha256,api.r[2].sha256);
assert.throws(()=>api.refs([rec[4][0],rec[3][1]]));assert.throws(()=>api.refs(rec[4].concat(rec[2][2])));assert.throws(()=>api.refs([rec[4][0],{...rec[4][1],role:'lanternreach-guardian'}]));assert.throws(()=>api.refs([rec[4][0],{...rec[4][1],nativeAsset:{...rec[4][1].nativeAsset,characterHash:'x'}}]));
for(const key of ['emberfall-lanternreach','emberfall-lanternreach-guardian','emberfall-lanternreach-southgate-b09','emberfall-lanternreach-aeloria-movement-b09'])assert.equal(h.split('data-project-template="'+key+'"').length-1,1);
assert(h.includes('id="ef625HeroRoster"'));assert(h.includes('data-lanternreach-hero="nyx"'));assert(h.includes('data-lanternreach-hero="aeloria"'));
assert(e.includes("s.lanternreach?.variant==='aeloria-b09'||s.lanternreach?.variant==='nyx-b09'"));
assert(e.includes("hasGuardian=variant==='guardian'||variant==='guardian-b09'"));
assert(e.includes("npcIdle?.advance(dt)"));
assert(fs.readFileSync(path.join(overlay,'index.html')).equals(Buffer.from(h)));
console.log('PASS: five exact saved schemas, old cards, solo roles, pins and tamper rejection');
