'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const source=fs.readFileSync(path.join(__dirname,'lanternreach_hero_panels.js'),'utf8'),css=fs.readFileSync(path.join(__dirname,'lanternreach_hero_panels.css'),'utf8');
const keys=['stats','equipped','skills','inventory'];let resets=0;
class Node{
 constructor(){this.dataset={};this.attrs={};this.hidden=false;this.listeners={};this.children=[];this.textContent='';this.parentElement=null;this.focused=false}
 setAttribute(k,v){this.attrs[k]=v} addEventListener(k,f){this.listeners[k]=f} focus(){this.focused=true} append(n){this.children.push(n);n.parentElement=this}
 set innerHTML(v){this.markup=v;this.panels={};this.fields={};for(const k of keys){const panel=new Node();panel.dataset.panel=k;panel.button=new Node();panel.content=new Node();panel.querySelector=s=>s==='button'?panel.button:s==='.ef637-content'?panel.content:null;this.panels[k]=panel;}for(const k of ['name','class','items','bagNote'])this.fields[k]=new Node();}
 querySelector(s){const p=s.match(/^\[data-panel="([^"]+)"\]( button)?$/);if(p)return p[2]?this.panels[p[1]]?.button:this.panels[p[1]];const f=s.match(/^\[data-ef637="([^"]+)"\]$/);return f?this.fields[f[1]]:null;}
}
const hud=new Node(),context=vm.createContext({ef194:{hud,down:new Set(['w']),resetStick:()=>resets++},currentProject:{arpg:{playableHero:'nyx'}},document:{createElement:()=>new Node()}});
vm.runInContext(source+'\nthis.api={refresh:ef637RefreshHeroPanels,toggle:ef637TogglePanel,clear:ef637ClearHeroPanels,state:ef637Panels,markup:ef637PanelMarkup};',context);
const a=context.api,s={inventory:[]},profile={name:'Moonstep',hero:'nyx'};
a.refresh(s,profile,true,true);const r=a.state.root;
assert(!r.hidden);assert.equal(r.fields.name.textContent,'Moonstep');assert.equal(r.fields.class.textContent,'Void Duelist');assert.equal(r.fields.items.textContent,'Empty');assert.match(r.fields.bagNote.textContent,/not connected/);
for(const k of keys){assert.equal(r.panels[k].dataset.open,'false');assert(r.panels[k].content.hidden);assert.equal(r.panels[k].button.attrs['aria-expanded'],'false')}
assert.equal(a.toggle('invalid'),false);r.panels.stats.button.onclick();assert.equal(r.panels.stats.dataset.open,'true');assert.equal(r.panels.equipped.dataset.open,'false');
for(const k of keys.slice(1))r.panels[k].button.onclick();assert.equal(a.state.open.size,4);assert(keys.every(k=>!r.panels[k].content.hidden&&r.panels[k].button.attrs['aria-expanded']==='true'));
a.toggle('skills',false);assert.equal(a.state.open.size,3);assert(r.panels.skills.content.hidden);assert(!r.panels.inventory.content.hidden);
const e={key:'Escape',target:{closest:()=>r.panels.inventory},preventDefault(){this.prevented=true},stopPropagation(){this.stopped=true}};
r.listeners.keydown(e);assert(e.prevented&&e.stopped);assert(r.panels.inventory.content.hidden&&r.panels.inventory.button.focused);
r.listeners.focusin({});assert.equal(context.ef194.down.size,0);assert.equal(resets,1);
s.inventory.push({name:'Actual existing loot'});a.refresh(s,profile,true,true);assert.equal(r.fields.items.textContent,'1 collected item');assert.match(r.fields.bagNote.textContent,/shape\/placement data is not connected/);assert.equal(a.state.open.size,2);assert.equal(hud.children.length,1);
a.refresh(s,profile,true,false);assert(r.hidden);assert.equal(a.state.open.size,0);assert.equal(a.toggle('stats'),false);
a.refresh({inventory:[]},{name:'Ember Crown',hero:'aeloria'},true,true);assert(!r.hidden);assert.equal(r.fields.class.textContent,'Emberdrake');assert.equal(a.state.open.size,0);
a.toggle('equipped');a.refresh({inventory:[]},profile,true,true);assert.equal(a.state.open.size,0);a.clear();assert(r.hidden);
assert.equal((a.markup().match(/<i><\/i>/g)||[]).length,29);assert.match(a.markup(),/Layout preview/);assert(!/115|65\/65|SLASH|BOLT|NOVA/.test(a.markup()));
assert.match(css,/flex:1 1 0/);assert.match(css,/pointer-events:none/);assert.match(css,/orientation:portrait/);assert.match(css,/min-height:44px/);assert.match(css,/overflow:auto/);
console.log('PASS four independent toggles; all/one per side; close on Escape/focus; empty actual inventory and no fake stats/abilities; session reset; scoped responsive rules');
