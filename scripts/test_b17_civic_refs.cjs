'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const [baseDir,newDir]=process.argv.slice(2);
const read=dir=>fs.readFileSync(path.join(dir,'swrlz-engine-v11.552.js'),'utf8');
function api(s){
 const a=s.indexOf('const efLanternreach={'),b=s.indexOf('async function efLanternreachPreload',a);assert(a>0&&b>a);
 const code=s.slice(a,b);
 return new Function(code+';return {efStarterSpecs,efStarterSpec,efStarterByTemplate,efLanternreachSoloTemplate,efLanternreachOwnReference,efLanternreachValidateReference,efLanternreachReferenceSet,prior:[efLanternreachRefs,efLanternreachGuardianRefs,efLanternreachB09Refs,efLanternreachAeloriaRefs,efLanternreachNyxRefs,efLanternreachNyxB11Refs,efLanternreachAeloriaB11Refs,efLanternreachNyxB14Refs,efLanternreachAeloriaB14Refs]};')();
}
const b=api(read(baseDir)),n=api(read(newDir));
assert.deepEqual(n.prior,b.prior);
for(const [key,spec] of Object.entries(b.efStarterSpecs))assert.deepEqual(n.efStarterSpec(key),spec);
assert.equal(Object.keys(n.efStarterSpecs).length,Object.keys(b.efStarterSpecs).length+2);
assert.equal(n.efStarterSpec('aeloria-b14-starter').refs.schema,'swyrl-lanternreach-assets-v27');
assert(!Object.values(n.efStarterSpecs).some(x=>x.refs.schema==='swyrl-lanternreach-assets-v28'));
const pins=JSON.parse(fs.readFileSync(path.join(__dirname,'b17-pins.json')));
for(const [hero,v] of [['nyx',29],['aeloria',30]]){
 const spec=n.efStarterSpec(hero+'-b17-starter');const refs=spec.refs;
 assert.equal(spec.map,'b17');assert.equal(refs.schema,'swyrl-lanternreach-assets-v'+v);assert.equal(refs.sha256,pins.sha256);assert.equal(refs.townHash,pins.mapSha256);assert.equal(refs.archive,pins.name);
 assert.equal(refs.characterHash,b.efStarterSpec(hero+'-b14-starter').refs.characterHash);
 assert.equal(n.efStarterByTemplate(n.efLanternreachSoloTemplate(hero,'b17')).variant,hero+'-b17-starter');
 const records=[{role:'lanternreach-town',nativeAsset:{...refs,asset:'town'}},{role:'emberfall-player',nativeAsset:{...refs,asset:'character'}}];
 assert.equal(n.efLanternreachReferenceSet(records),spec.variant);
 for(const key of Object.keys(refs)){if(key==='schema')continue;const tampered=structuredClone(records);tampered[0].nativeAsset[key]='forged';assert.throws(()=>n.efLanternreachReferenceSet(tampered),/Invalid starter/);}
 const wrongRole=structuredClone(records);wrongRole[0].role='emberfall-player';assert.throws(()=>n.efLanternreachReferenceSet(wrongRole));
 const extraKey=structuredClone(records);extraKey[1].nativeAsset.extra='forged';assert.throws(()=>n.efLanternreachReferenceSet(extraKey));
 assert.throws(()=>n.efLanternreachReferenceSet([records[0]]));
 assert.throws(()=>n.efLanternreachReferenceSet([records[0],records[0]]));
 const mixed=structuredClone(records);mixed[1].nativeAsset={...b.efStarterSpec(hero+'-b14-starter').refs,asset:'character'};assert.throws(()=>n.efLanternreachReferenceSet(mixed));
}
for(const h of ['nyx','aeloria'])for(const m of ['b09','b11','b14'])assert.equal(n.efLanternreachSoloTemplate(h,m),b.efLanternreachSoloTemplate(h,m));
const e=read(newDir),old=read(baseDir);assert(e.includes("const mapOptions=['b17','b14','b11','b09'];"));assert(e.includes("||'b14';"));assert(e.includes("if(civicPass!==!!civicRoster)"));
for(const h of ['index.html','modeler.html']){
 const s=fs.readFileSync(path.join(newDir,h),'utf8'),prior=fs.readFileSync(path.join(baseDir,h),'utf8');
 const a=prior.indexOf('loadB14Town:'),z=prior.indexOf('loadMenuStage:',a);assert(s.includes(prior.slice(a,z)),'B14 pinned loader bytes changed');
 assert(s.includes('id="ef628B14" name="ef628MapChoice" type="radio" value="b14" checked'));assert(s.includes('id="ef628B17"'));assert(s.includes('loadB17Town:'));assert(s.includes('loadCivicNpc:'));
}
// Exercise the exact movement helper at 16 synthetic approaches. Private actual
// mesh/collision tests are a separate test with exact owner bytes.
const start=e.indexOf('function efB17CivicMove'),end=e.indexOf('async function efPrepareLanternreach',start);
const move=new Function(e.slice(start,end)+';return efB17CivicMove')();
class V{constructor(x,y,z){Object.assign(this,{x,y,z})}clone(){return new V(this.x,this.y,this.z)}}
const c={radius:.45,move(p,dx,dz){return new V(p.x+dx,p.y,p.z+dz)}};
const civic=Object.values(pins.npcRoster).map(pin=>({pin,actor:{root:{position:new V(...pin.position)}}}));
const checks=[];
for(const n of civic){const q=n.actor.root.position;for(const dir of [1,-1]){
 const a=new V(q.x+dir*3,q.y,q.z),p=move(c,a,-dir*6,0,civic);
 assert(Math.hypot(p.x-q.x,p.z-q.z)>=1-1e-6);assert((p.x-q.x)*dir>=0,'tunnel through occupied NPC');
 const retreat=move(c,p,dir*2,0,civic);assert(Math.hypot(retreat.x-q.x,retreat.z-q.z)>Math.hypot(p.x-q.x,p.z-q.z));
 checks.push({role:n.pin.name,dir});
}}
assert.equal(checks.length,16);console.log('PASS B17 strict refs, old refs and loader unchanged, explicit menu, 16 non-tunnel/retreat checks');
