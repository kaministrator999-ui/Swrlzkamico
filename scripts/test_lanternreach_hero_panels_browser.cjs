'use strict';
// DOM-only browser QA, deliberately no WebGL/world assets. Actual native map
// and user-private character receipt are a separate release gate.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{chromium}=require('playwright');
const dir=path.resolve(process.argv[2],'overlay'),runtime=fs.readFileSync(path.join(dir,'swrlz-engine-v11.552.js'),'utf8'),html=fs.readFileSync(path.join(dir,'modeler.html'),'utf8');
const style=id=>{const m=html.match(new RegExp('<style id="'+id+'">([\\s\\S]*?)</style>'));assert(m,id);return m[1];};
const a=runtime.indexOf('const ef637PanelKeys='),b=runtime.indexOf('function ef194RefreshHud(force=false){',a);assert(a>=0&&b>a);
const source=runtime.slice(a,b),read=page=>page.evaluate(()=>{const rect=e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]},panels={};for(const el of document.querySelectorAll('.ef637-panel'))panels[el.dataset.panel]={expanded:el.dataset.open==='true',rect:rect(el),button:rect(el.querySelector('button')),content:rect(el.querySelector('.ef637-content'))};return {viewport:[innerWidth,innerHeight],panels,stick:rect(document.getElementById('ef194MoveStick')),zoom:rect(document.getElementById('ef634ViewControls')),hud:rect(document.querySelector('.ef194-top')),menu:rect(document.getElementById('ef628ReturnMenu')),rootHidden:document.getElementById('ef637HeroPanels').hidden}});
const overlap=(x,y)=>x[2]>0&&x[3]>0&&y[2]>0&&y[3]>0&&x[0]<y[0]+y[2]&&y[0]<x[0]+x[2]&&x[1]<y[1]+y[3]&&y[1]<x[1]+x[3];
function check(r){const [w,h]=r.viewport;for(const p of Object.values(r.panels)){const x=p.rect;assert(x[0]>=0&&x[1]>=0&&x[0]+x[2]<=w+1&&x[1]+x[3]<=h+1,JSON.stringify(r));assert(p.button[3]>=44-1);assert(!overlap(x,r.stick)&&!overlap(x,r.zoom)&&!overlap(x,r.hud)&&!overlap(x,r.menu),JSON.stringify(r));}const v=Object.values(r.panels);for(let i=0;i<v.length;i++)for(let j=i+1;j<v.length;j++)assert(!overlap(v[i].rect,v[j].rect));assert(r.panels.stats.rect[0]+r.panels.stats.rect[2]<w/2&&r.panels.skills.rect[0]>w/2);}
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_BIN||chromium.executablePath(),args:['--no-sandbox','--disable-dev-shm-usage']});try{
 const p=await browser.newPage({viewport:{width:915,height:412},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await p.setContent('<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>html,body{margin:0;width:100%;height:100%;background:#295144} #ef194Hud{position:absolute;inset:0;pointer-events:none} #ef194Hud *{box-sizing:border-box} #ef194Hud .ef194-top,#ef628ReturnMenu,#ef194MoveStick{position:absolute} .ef194-heading{display:flex;flex-direction:column} #ef194MoveStick>div{position:absolute} #ef628ReturnMenu{pointer-events:auto}</style><style>'+style('ef634PortraitPlayStyle')+style('ef637HeroPanelStyle')+'</style></head><body class="ef628-game-session"><section id="ef194Hud" data-ef634-standalone="true"><div class="ef194-top"><div class="ef194-heading"><strong>LANTERNREACH</strong><span>Moonstep QA</span><small class="ef634-hero-role">Void Duelist</small></div></div><button id="ef628ReturnMenu">Menu</button><div id="ef194MoveStick"><div></div></div><div id="ef634ViewControls"><button>−</button><button>+</button></div></section></body></html>');
 await p.evaluate(code=>{window.ef194={hud:document.getElementById('ef194Hud'),down:new Set(),resetStick(){}};window.currentProject={arpg:{playableHero:'nyx'}};window.fixtureSession={inventory:[]};(0,eval)(code+'\nwindow.fixtureRefresh=ef637RefreshHeroPanels;window.fixtureClear=ef637ClearHeroPanels;');window.fixtureRefresh(window.fixtureSession,{name:'Moonstep',hero:'nyx'},true,true);},source);
 const closed=await read(p);check(closed);assert(Object.values(closed.panels).every(x=>!x.expanded));
 const buttons=k=>p.locator('[data-panel="'+k+'"] button');
 await buttons('inventory').tap();const one=await read(p);check(one);assert(one.panels.inventory.rect[3]>one.panels.skills.rect[3]*2);assert(one.panels.inventory.expanded);
 for(const k of ['stats','skills','equipped'])await buttons(k).tap();
 const all=await read(p);check(all);assert(Object.values(all.panels).every(x=>x.expanded));assert(Math.abs(all.panels.inventory.rect[3]-all.panels.skills.rect[3])<2);assert(Math.abs(all.panels.stats.rect[3]-all.panels.equipped.rect[3])<2);
 assert(one.panels.inventory.rect[3]>all.panels.inventory.rect[3]+20);
 await buttons('equipped').focus();await p.keyboard.press('Escape');assert(!(await read(p)).panels.equipped.expanded);
 await buttons('equipped').press('Space');assert((await read(p)).panels.equipped.expanded);
 await p.setViewportSize({width:412,height:915});const portrait=await read(p);check(portrait);assert(Object.values(portrait.panels).every(x=>x.expanded));
 await p.setViewportSize({width:915,height:412});check(await read(p));
 await p.evaluate(()=>window.fixtureClear());assert((await read(p)).rootHidden);
 await p.evaluate(()=>window.fixtureRefresh({inventory:[]},{name:'Ember Crown',hero:'aeloria'},true,true));const next=await read(p);check(next);assert(Object.values(next.panels).every(x=>!x.expanded));
 console.log('PASS DOM-only actual CSS landscape/portrait, zero overlapping panels/controls, one side expands, all four equal split, keyboard Escape/Space, force-hidden/session reset');
}finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1});
