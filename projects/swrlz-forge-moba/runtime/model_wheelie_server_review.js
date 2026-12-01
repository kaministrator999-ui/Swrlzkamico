/* QA-only companion to the existing fixed OVH screenshot sequence.
 * Never changes the UV receipt or the engine's test results.
 * After the genuine UV close click, verify live DOM targets and native actions,
 * then leave the wheel open for the existing final screenshot.
 * This file must never be included in production pages.
 */
(function(){
'use strict';
if(new URLSearchParams(location.search).get('serverqa')!=='1')return;
const q=s=>document.querySelector(s);
const api=()=>window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474;
const wheel=()=>q('#seModelWheel');
const require=(v,m)=>{if(!v)throw Error('WHEELIE QA: '+m)};
const hit=e=>{if(!e||e.disabled)return false;const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.left>=-1&&r.top>=-1&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1&&e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))};
function click(e,label){require(hit(e),label+' is not reachable');e.click()}
function finishOpening(){for(const a of q('#seModelWheel .se-wheel-stage')?.getAnimations()||[])a.finish()}
function open(){click(q('#seModelWheelLaunch'),'launcher');require(!wheel()?.hidden,'wheel did not open');finishOpening()}
function category(name){const before=JSON.stringify(api().inspect());click(q('#seModelWheel [data-family="'+name+'"]'),name);require(JSON.stringify(api().inspect())===before,'browsing altered active model tool');require(wheel().querySelectorAll('.se-wheel-tool').length>0,name+' empty')}
function tool(name){return [...wheel().querySelectorAll('.se-wheel-tool')].find(b=>b.textContent.trim()===name)}
async function run(){
 require(api()?.inspect()&&window.SWYRL_ENGINE_MODEL_WHEELIE,'native controls or wheel missing');
 const head=q('#modelAtelierPanel .atelier-head'),crown=q('#seModelWheelCrown'),launcher=q('#seModelWheelLaunch'),rail=q('#modelAtelierToolRail');
 require(crown&&hit(launcher)&&getComputedStyle(rail).display==='none','crown missing or legacy category rail visible');
 const cr=crown.getBoundingClientRect(),lr=launcher.getBoundingClientRect();
 require(Math.abs(cr.left+cr.width/2-lr.left-lr.width/2)<3,'§ not centered in crown');
 require([...head.children].filter(e=>e!==crown&&e.id!=='se355UVEditorOpen').every(e=>!e.getClientRects().length),'legacy header visible');
 require(hit(q('#se355UVEditorOpen')),'native UV shortcut unreachable');
 const tabs=q('#modelAtelierPanel>.se187-model-tabs'),uv=q('#se355UVEditorOpen');
 require(tabs&&getComputedStyle(tabs).display==='none','old global navigation visible');
 require(cr.top>=0&&cr.top<22,'crown is not the top header');
 require(getComputedStyle(uv,'::after').content.includes('UV EDITOR')&&getComputedStyle(uv).fontSize==='0px'&&getComputedStyle(uv,'::before').content==='none','duplicate UV label');
 require(q('#seModelWheelCrown .se-wheel-crown-mark')&&hit(q('#seModelWheelCrown .se-wheel-crown-mark')),'crown model mark missing');
 require(cr.height>=64&&lr.height>=58&&parseFloat(getComputedStyle(launcher).fontSize)>=39,'undersized crown or §');
 const dock=q('#modelAtelierPanel .atelier-viewport-controls'),compass=q('#modelAtelierPanel .se430-camera-orientation');
 if(dock?.getClientRects().length&&compass?.getClientRects().length){
  const d=dock.getBoundingClientRect(),c=compass.getBoundingClientRect();
  require(Math.min(d.right,c.right)-Math.max(d.left,c.left)<=1||Math.min(d.bottom,c.bottom)-Math.max(d.top,c.top)<=1,'camera orientation overlaps viewport dock');
  require(c.bottom<=innerHeight&&c.top>=0,'camera compass outside viewport');
 }

 const library=q('#se251ModelLibrary'),libraryToggle=q('#seModelWheelCrown .se-wheel-crown-name');
 require(library&&getComputedStyle(library).display==='none','mesh library taking viewport by default');
 click(libraryToggle,'mesh library toggle');
 require(libraryToggle.getAttribute('aria-expanded')==='true'&&library.getBoundingClientRect().width>100&&getComputedStyle(library).visibility!=='hidden','mesh drawer did not reopen');
 click(libraryToggle,'mesh library toggle');
 require(libraryToggle.getAttribute('aria-expanded')==='false'&&getComputedStyle(library).display==='none','mesh drawer did not close completely');

 open();category('Studio');click(tool('Studio controls'),'Studio controls');
 require(wheel().hidden&&head.dataset.seWheelStudioOpen==='true','studio controls did not open');
 require(hit(q('#se320ModelProjects'))||hit(q('#se496ModeTabs button')),'studio navigation inaccessible');
 require(getComputedStyle(tabs).display!=='none','Studio navigation did not restore global tabs');
 open();require(!head.hasAttribute('data-se-wheel-studio-open'),'old header did not collapse on reopening');

 const names=window.SWYRL_ENGINE_MODEL_WHEELIE.inspect().availableFamilies;
 require(['Meshes','Transform','Sculpt','Lasso','Topology','Face','Appearance','Studio'].every(n=>names.includes(n)),'required modeling category missing '+JSON.stringify(names));
 require(wheel().querySelectorAll('[data-family]').length===names.length,'visible category count mismatch');
 for(const name of names){
  category(name);
  const controls=[...wheel().querySelectorAll('button')].filter(b=>!b.disabled&&b.getClientRects().length);
  require(controls.every(hit),name+' contains obscured or clipped wheel controls');
  require(controls.every(b=>b.getBoundingClientRect().height>=43),'undersized touch target in '+name);
  for(const label of wheel().querySelectorAll('.se-wheel-label')){
   const lb=label.getBoundingClientRect(),bb=label.parentElement.getBoundingClientRect();
   require(label.scrollWidth<=label.clientWidth+1&&lb.left>=bb.left-1&&lb.right<=bb.right+1&&lb.top>=bb.top-1&&lb.bottom<=bb.bottom+1,'clipped label '+label.textContent);
  }

  for(let i=0;i<controls.length;i++)for(let j=i+1;j<controls.length;j++){
   const a=controls[i].getBoundingClientRect(),b=controls[j].getBoundingClientRect();
   require(Math.min(a.right,b.right)-Math.max(a.left,b.left)<=1||Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)<=1,name+' overlapping '+controls[i].textContent+' and '+controls[j].textContent);
  }
 }
 category('Sculpt');click(q('#seModelWheel .se-wheel-page'),'next tool page');require(!!tool('Repair normals'),'second Sculpt page missing');
 category('Topology');click(tool('Extrude'),'native Extrude');require(wheel().hidden&&api().inspect().tool==='Extrude','native Extrude not selected');
 require(!window.SWYRL_ENGINE_MODEL_WORKSHOP?.inspect?.()?.preview?.active,'unexpected geometry preview');
 open();category('Transform');
 const transforms=[];
 for(const name of ['Move','Rotate','Scale']){
  const b=tool(name);require(b,'missing '+name);
  require(!b.disabled,name+' disabled on selected starter mesh');
  click(b,name);
  require(wheel().hidden&&q('#se320ModelTransform [data-se320-transform="'+name.toLowerCase()+'"]')?.getAttribute('aria-pressed')==='true',name+' native mode mismatch');
  transforms.push(name);open();category('Transform');
 }
 require(transforms.length===3,'incomplete native transform review');
 q('#seModelWheel .se-wheel-hub').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
 require(wheel().hidden,'Escape failed');
 open();category('Sculpt');
 require(q('#seModelWheel .sw-dragon-body')?.getAttribute('d'),'dragon artwork missing');
 // Report only after every required native control has passed.
 const note=document.createElement('div');note.textContent='OVH POLISH QA · fitted labels · retractable meshes · '+names.length+' native categories · pagination · Extrude · transforms '+transforms.length+'/3';
 Object.assign(note.style,{position:'fixed',left:'8px',top:'8px',maxWidth:'calc(100vw - 16px)',color:'#e9dfff',background:'#171c2c',border:'1px solid #8b75ae',borderRadius:'6px',padding:'6px',font:'12px system-ui',zIndex:'2147483000',pointerEvents:'none'});
 document.body.append(note);
}
let started=false;
document.addEventListener('click',e=>{
 if(started||!e.target?.closest?.('[data-se556-view]'))return;
 started=true;
 const trigger=()=>{
  if(q('#se552UVHost'))return false;
  run().catch(e=>setTimeout(()=>{throw e},0));return true;
 };
 // The fixed runner captures its final native screenshot after the UV panel closes.
 // This hook never intercepts or changes the UV check.
 setTimeout(()=>{if(trigger())return;const ob=new MutationObserver(()=>{if(trigger())ob.disconnect()});ob.observe(document.body,{childList:true,subtree:true});setTimeout(()=>ob.disconnect(),10000)},0);
},true);
})();
