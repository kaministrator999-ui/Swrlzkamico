'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const src=fs.readFileSync(path.join(__dirname,'lanternreach_vr_spatial_r08.js'),'utf8');
const code=src.slice(0,src.indexOf('const ef639PanelSize=q=>'));
const store=new Map();let deny=false;
const context=vm.createContext({currentProject:{arpg:{characterProfile:{id:'profile-a',hero:'nyx'},playableHero:'nyx'}},localStorage:{getItem:k=>store.get(k)||null,setItem:(k,v)=>{if(deny)throw Error('denied');store.set(k,v);}}});
vm.runInContext(code+'\nthis.api={ef639SkillCatalog,ef639SkillStoreKey,ef639SanitizeBindings,ef639SkillDirection,ef639SkillSelect,ef639CreateSkillState,ef639AssignSkill,EF639_PAPER_DOLL,ef639OrbContains,EF639_SKILL_DIRECTIONS,EF639_ACTIVE_ORB,ef639MenuButtonIndex,ef639HoldStep,ef639LeftHoldActions,EF639_MENU_HOLD_MS,EF639_BUTTON_SURFACES,ef639ControllerUvAnchor,ef639HoldProgress,EF639_CONTROLLER_ASSETS};',context);
const a=context.api, plain=x=>JSON.parse(JSON.stringify(x));
// Pure fixture abilities exercise the control contract only, never real Lanternreach content.
const s={classSkills:[{id:'qa_one',label:'QA one',unlocked:true},{id:'qa_two',label:'QA two',unlocked:true},{id:'locked',label:'Locked',unlocked:false},{id:'invalid space',label:'Invalid',unlocked:true},{id:'qa_one',label:'duplicate',unlocked:true}]};
const c=a.ef639SkillCatalog(s);assert.deepEqual(plain(c.map(x=>x.id)),['qa_one','qa_two']);assert.equal(a.ef639SkillCatalog({skills:{slash:1,bolt:1,nova:1}}).length,0);
const v={session:s,skill:a.ef639CreateSkillState(s),dirty:false};assert.deepEqual(plain(v.skill.bindings),{up:null,left:null,right:null,down:null});
v.skill.assignDirection='up';assert(!a.ef639AssignSkill(v,'locked'));assert(a.ef639AssignSkill(v,'qa_one'));v.skill.assignDirection='right';assert(a.ef639AssignSkill(v,'qa_two'));
assert.equal(a.ef639SkillDirection(.2,.1,'right'),null);assert.equal(a.ef639SkillDirection(.5,.1,'right'),'right');assert.equal(a.ef639SkillDirection(.9,.8,'right'),'right');
assert(a.ef639SkillSelect(v.skill,0,-1,c,false));assert.equal(v.skill.active,'qa_one');assert(!a.ef639SkillSelect(v.skill,0,-1,c,false));assert(!a.ef639SkillSelect(v.skill,0,0,c,false));assert.equal(v.skill.active,'qa_one');
assert(a.ef639SkillSelect(v.skill,1,0,c,false));assert.equal(v.skill.active,'qa_two');
assert(!a.ef639SkillSelect(v.skill,0,1,c,false));assert.equal(v.skill.active,'qa_two');
assert(!a.ef639SkillSelect(v.skill,0,-1,c,true));assert.equal(v.skill.active,'qa_two');assert(!a.ef639SkillSelect(v.skill,0,-1,c,false));assert.equal(v.skill.active,'qa_two');assert(!a.ef639SkillSelect(v.skill,0,0,c,false));assert(a.ef639SkillSelect(v.skill,0,-1,c,false));assert.equal(v.skill.active,'qa_one');
const duplicate={bindings:{up:'qa_one',right:'qa_one',left:null,down:null},active:'qa_one',activeDirection:'up',stickSector:null};assert(a.ef639SkillSelect(duplicate,1,0,c,false));assert.equal(duplicate.activeDirection,'right');
const restored=a.ef639CreateSkillState(s);assert.equal(restored.bindings.up,'qa_one');assert.equal(restored.bindings.right,'qa_two');
context.currentProject.arpg.characterProfile.id='profile-b';assert.equal(a.ef639CreateSkillState(s).bindings.up,null);
v.skill.assignDirection='up';deny=true;assert(!a.ef639AssignSkill(v,null));assert.equal(v.skill.bindings.up,'qa_one');deny=false;assert(a.ef639AssignSkill(v,null));assert.equal(v.skill.active,null);assert.equal(v.skill.bindings.up,null);
for(const o of a.EF639_SKILL_DIRECTIONS){assert(a.ef639OrbContains(o,o.cx,o.cy));assert(a.ef639OrbContains(o,o.cx+o.r,o.cy));assert(!a.ef639OrbContains(o,o.cx+o.r,o.cy+o.r));assert(!a.ef639OrbContains(o,Infinity,o.cy));assert(Math.hypot(o.cx-a.EF639_ACTIVE_ORB.cx,o.cy-a.EF639_ACTIVE_ORB.cy)>o.r+a.EF639_ACTIVE_ORB.r);}
for(let i=0;i<a.EF639_SKILL_DIRECTIONS.length;i++)for(let j=i+1;j<a.EF639_SKILL_DIRECTIONS.length;j++){const x=a.EF639_SKILL_DIRECTIONS[i],y=a.EF639_SKILL_DIRECTIONS[j];assert(Math.hypot(x.cx-y.cx,x.cy-y.cy)>x.r+y.r)}
const boxes=a.EF639_PAPER_DOLL;assert.equal(new Set(boxes.map(x=>x[0])).size,10);
for(let i=0;i<boxes.length;i++){const [,x,y,w,h]=boxes[i];assert(x>=26&&y>=128&&x+w<=876&&y+h<=538);for(let j=i+1;j<boxes.length;j++){const [,X,Y,W,H]=boxes[j];assert(x+w<=X||X+W<=x||y+h<=Y||Y+H<=y,'overlap '+boxes[i][0]+' '+boxes[j][0]);}}
console.log('PASS circular orb hit geometry, paper-doll geometry and directional skill binding, persistence, locked rejection, deadzone, hysteresis, modal gating, empty slot preservation, storage failure and no fake class catalog');

const buttons=Array.from({length:8},()=>({pressed:false,value:0})),profile={handedness:'left',profiles:['meta-quest-touch-plus-v2'],gamepad:{mapping:'xr-standard',buttons}};
assert.equal(a.ef639MenuButtonIndex(profile),7);assert.equal(a.ef639MenuButtonIndex({...profile,handedness:'right'}),-1);
assert.equal(a.ef639MenuButtonIndex({...profile,gamepad:{mapping:'xr-standard',buttons:buttons.slice(0,7)}}),-1);
assert.equal(a.ef639MenuButtonIndex({...profile,profiles:['unknown']}),-1);
let state={},now=0,step=(x,m,vis=true,source=profile,t=now)=>a.ef639LeftHoldActions(state,source,x,m,t,vis);
// A held-on-connect control must not trigger until released.
assert.equal(step(false,true),null);now=600;assert.equal(step(false,true),null);assert.equal(step(false,false),null);
now=700;assert.equal(step(false,true),null);now=1049;assert.equal(step(false,true),null);now=1050;assert.equal(step(false,true),'menu-hold');now=1800;assert.equal(step(false,true),null);assert.equal(step(false,false),null);
now=1900;assert.equal(step(true,false),null);now=2000;assert.equal(step(false,false),'x-tap');
now=2100;assert.equal(step(true,false),null);now=2450;assert.equal(step(true,false),'x-hold');now=2500;assert.equal(step(false,false),null);
// Simultaneous presses are one action; lost focus cancels the hold.
now=2600;assert.equal(step(true,true),null);now=2950;assert.equal(step(true,true),'menu-hold');now=3000;assert.equal(step(true,false),null);now=3400;assert.equal(step(true,false),null);assert.equal(step(false,false),null);
now=3500;assert.equal(step(false,true),null);now=3700;assert.equal(step(false,true,false),null);now=4100;assert.equal(step(false,true),null);assert.equal(step(false,false),null);
console.log('PASS Quest Menu-exposed profile guard, 350ms hold, single-fire, X hold/tap, simultaneous input, focus loss and initial hold suppression');

const suppliedRoot=process.argv[2]||path.join(__dirname,'controller-assets'),crypto=require('node:crypto');
for(const side of ['left','right']){const p=path.join(suppliedRoot,side+'.json'),b=fs.readFileSync(p);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),a.EF639_CONTROLLER_ASSETS[side].sha);assert.equal(b.length,a.EF639_CONTROLLER_ASSETS[side].bytes);const asset=JSON.parse(b);assert.equal(asset.parts.length,7);if(side==='left'){for(const k of ['menu','x']){const uv=a.ef639ControllerUvAnchor(asset,a.EF639_BUTTON_SURFACES[k]);assert(uv&&uv.point.length===3&&Math.abs(Math.hypot(...uv.normal)-1)<1e-6);assert(uv.normal[1]>.6&&uv.normal[2]<-.5);}}}
assert.equal(a.ef639HoldProgress({downAt:100},true,275),.5);assert.equal(a.ef639HoldProgress({downAt:100},true,450),1);assert.equal(a.ef639HoldProgress({downAt:100},false,450),0);console.log('PASS exact original controller asset hashes, menu and X UV surface anchor, hold progress');
