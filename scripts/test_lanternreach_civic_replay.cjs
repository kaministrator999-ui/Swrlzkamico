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

const node=()=>({hidden:true,textContent:'',focus(){this.focused=true;}});
const nodes=Object.fromEntries(['ef627Talk','ef627Dialogue','ef627CivicHint','ef627Greeting','ef627Leave'].map(id=>[id,node()]));
const classes=new Set(),hud={querySelector:s=>nodes[s.slice(1)],classList:{contains:k=>classes.has(k),toggle:(k,v)=>v?classes.add(k):classes.delete(k)}};
let near=false,stickReset=0;const runtime={hud,down:new Set(['w']),resetStick:()=>stickReset++,session:{hero:{position:{x:0,y:0,z:150}},target:{},attackTarget:{},civicTalks:0,civicDialogue:false,lanternreach:{resident:true,residentApproach:()=>({near,anchor:[5.7,0,90],approachDistance:60}),placement:{greeting:'Fixture greeting'}}}};
const context=vm.createContext({ef194:runtime,paused:false,renderer:{xr:{isPresenting:false}},Math});
const civicUi=vm.runInContext(e.slice(e.indexOf('function ef627CivicRefresh(){'),e.indexOf('function ef194Update(dt){'))+'\n({refresh:ef627CivicRefresh,talk:ef627CivicTalk,close:ef627CivicClose})',context);
civicUi.refresh();assert.equal(nodes.ef627Talk.hidden,true);assert.equal(nodes.ef627CivicHint.hidden,false);assert.equal(civicUi.talk(),false);assert.equal(runtime.session.civicTalks,0);
near=true;civicUi.refresh();assert.equal(nodes.ef627Talk.hidden,false);assert.equal(nodes.ef627CivicHint.hidden,true);assert.equal(civicUi.talk(),true);assert.equal(runtime.session.civicTalks,1);assert.equal(runtime.session.target,null);assert.equal(runtime.session.attackTarget,null);assert.equal(runtime.down.size,0);assert.equal(stickReset,1);assert.equal(nodes.ef627Greeting.textContent,'Fixture greeting');assert.equal(nodes.ef627Dialogue.hidden,false);assert.equal(civicUi.close(),true);assert.equal(nodes.ef627Dialogue.hidden,true);
assert.equal(civicUi.talk(),true);near=false;civicUi.refresh();assert.equal(runtime.session.civicDialogue,false);assert.equal(nodes.ef627Dialogue.hidden,true);assert.equal(nodes.ef627Talk.hidden,true);
near=true;assert.equal(civicUi.talk(),true);context.paused=true;civicUi.refresh();assert.equal(runtime.session.civicDialogue,false);assert.equal(civicUi.talk(),false);context.paused=false;context.renderer.xr.isPresenting=true;civicUi.refresh();assert.equal(nodes.ef627Talk.hidden,true);assert.equal(civicUi.talk(),false);
runtime.session=null;civicUi.refresh();assert.equal(nodes.ef627CivicHint.hidden,true);assert.equal(classes.size,0);
console.log('PASS civic interaction state: out-of-range, open, movement target clearing, explicit close, walk-away, paused, XR and session cleanup');


const priorJS=fs.readFileSync(base+'/swrlz-engine-v11.552.js','utf8');
const region=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i);return s.slice(i,j)};
assert.equal(region(e,"const key='swyrl.emberfall.character-roster.v1'"," function render(){"),region(priorJS,"const key='swyrl.emberfall.character-roster.v1'"," function render(){"));
assert(h.includes('id="ef628Civic" type="checkbox"'));assert(!h.includes('id="ef628Civic" type="checkbox" checked'));assert(h.includes('id="ef628B09" type="checkbox"'));
assert(e.includes("civic=q('ef628Civic').checked;"));assert(e.includes("selectedProfile.hero+'-'+map+(civic?'-civic':'')"));assert(e.includes("const template=civic?('emberfall-lanternreach-'+selectedProfile.hero+'-'+map+'-civic')"));
assert(e.includes("if(civic)window.SWYRL_ENGINE_WORKSPACES?.change?.('game');"));
assert(e.includes("if(lanternreach)efInstallLanternreachDuskSky(group);"));assert(e.includes("efLanternreachCameraFrame(perspectiveCamera.aspect,s.cameraDistance)"));
assert(h.includes('html body.ef628-game-session #ef194Hud :is(#ef627Talk,#ef627Dialogue,#ef627CivicHint){bottom:22px}'));
console.log('PASS exact existing local profile validation/read/write, unchecked menu preference, explicit B09/B11 civic variant, sky and camera hooks retained');
