'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(path.join(__dirname,'lanternreach_landscape_hud.js'),'utf8');
class El{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.textContent='';this.disabled=false;this.title='';this.className='';this.id='';this.attrs={}}
 append(e){this.children.push(e)}
 setAttribute(k,v){this.attrs[k]=v}
 removeAttribute(k){delete this.attrs[k];if(k==='title')this.title=''}
 querySelector(s){
  const parts=s.split(' ');if(parts.length>1)return this.querySelector(parts[0])?.querySelector(parts.slice(1).join(' '))||null;
  const match=e=>s.startsWith('#')?e.id===s.slice(1):s.startsWith('.')?e.className===s.slice(1):e.tagName===s;
  for(const c of this.children){if(match(c))return c;const e=c.querySelector(s);if(e)return e}return null;
 }
}
const h=new El('section'),heading=new El('div');heading.className='ef194-heading';const brand=new El('strong');brand.textContent='EMBERFALL';const name=new El('span');name.id='ef628HeroDisplay';heading.append(brand);heading.append(name);h.append(heading);
const s={lanternreach:{},cameraDistance:1,pet:{name:'Wayfarer Lantern · companion',userData:{ef194Runtime:true},visible:true}},profile={name:'Moonstep',hero:'nyx'},bodyClasses=new Set(['ef628-game-session']);
let moves=0,refresh=0;
let coarse=true;const context=vm.createContext({window:{matchMedia:()=>({matches:coarse}),innerWidth:915,innerHeight:412},ef194:{hud:h,session:s},currentProject:{arpg:{exploration:true,playableHero:'nyx'}},renderer:{xr:{isPresenting:false}},THREE:{MathUtils:{clamp:(v,a,b)=>Math.min(b,Math.max(a,v))}},document:{body:{classList:{contains:k=>bodyClasses.has(k)}},createElement:t=>new El(t)},ef194MoveCamera:()=>moves++,ef194RefreshHud:()=>refresh++});
vm.runInContext(source,context);
const active=()=>context.ef634HandheldPlayActive(s);
assert(active());context.ef634RefreshHandheldHud(s,profile,true,active());assert.equal(h.dataset.ef634Standalone,'true');assert.equal(brand.textContent,'LANTERNREACH');assert.equal(heading.querySelector('.ef634-hero-role').textContent,'Void Duelist');assert.equal(name.title,'Moonstep');assert.equal(s.pet.visible,false);
const controls=h.querySelector('#ef634ViewControls');assert(controls);assert.equal(controls.attrs['aria-label'],'Adjust game view');assert.equal(controls.children.length,2);
context.ef634RefreshHandheldHud(s,profile,true,active());assert.equal(h.children.filter(e=>e.id==='ef634ViewControls').length,1);assert.equal(heading.children.length,3);
controls.querySelector('#ef634ZoomIn').onclick();assert.equal(s.cameraDistance,.92);assert.equal(moves,1);assert.equal(refresh,1);
for(let i=0;i<20;i++)controls.querySelector('#ef634ZoomIn').onclick();assert.equal(s.cameraDistance,.73);context.ef634RefreshHandheldHud(s,profile,true,active());assert(controls.querySelector('#ef634ZoomIn').disabled);
for(let i=0;i<20;i++)controls.querySelector('#ef634ZoomOut').onclick();assert.equal(s.cameraDistance,1.55);context.ef634RefreshHandheldHud(s,profile,true,active());assert(controls.querySelector('#ef634ZoomOut').disabled);
context.renderer.xr.isPresenting=true;assert(!active());assert.equal(context.ef634HandheldZoom(.92),false);assert.equal(s.cameraDistance,1.55);context.ef634RefreshHandheldHud(s,profile,true,active());assert.equal(h.dataset.ef634Standalone,undefined);assert.equal(brand.textContent,'EMBERFALL');assert.equal(s.pet.visible,true);
context.renderer.xr.isPresenting=false;bodyClasses.delete('ef628-game-session');assert(!active());assert.equal(context.ef634HandheldZoom(.92),false);
bodyClasses.add('ef628-game-session');context.currentProject.arpg.exploration=false;assert(!active());context.currentProject.arpg.exploration=true;assert(active());s.lanternreach=null;assert(!active());s.lanternreach={};
coarse=false;assert(!active());context.ef634RefreshHandheldHud(s,profile,true,active());assert.equal(h.dataset.ef634Standalone,undefined);coarse=true;context.window.innerWidth=1280;context.window.innerHeight=800;assert(!active());context.window.innerWidth=412;context.window.innerHeight=915;assert(active());
s.pet={name:'Authored companion',userData:{ef194Runtime:false},visible:true};context.ef634RefreshHandheldHud(s,{name:'Ember Crown',hero:'aeloria'},true,active());assert(s.pet.visible);assert.equal(heading.querySelector('.ef634-hero-role').textContent,'Emberdrake');
const css=fs.readFileSync(path.join(__dirname,'lanternreach_landscape_hud.css'),'utf8');
assert(css.includes('data-ef634-standalone="true"')&&css.includes('.ef194-bars,.ef194-overview')&&css.includes('env(safe-area-inset-bottom')&&css.includes('@media(orientation:portrait)')&&css.includes('ef627Dialogue:not([hidden])'));
console.log('PASS standalone exploration identity, real clamped zoom, no duplicate controls, desktop/XR/editor/non-exploration isolation, landscape-first safe-area rules');
