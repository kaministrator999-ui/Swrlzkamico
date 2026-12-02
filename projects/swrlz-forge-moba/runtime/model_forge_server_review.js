/* Candidate-only Model Forge verification on the existing OVH browser sequence. */
(function(){
'use strict';
if(new URLSearchParams(location.search).get('serverqa')!=='1')return;
const q=s=>document.querySelector(s), req=(v,m)=>{if(!v)throw Error('MODEL FORGE QA: '+m)};
const visible=e=>!!e&&!e.hidden&&e.getClientRects().length>0;
const click=e=>{req(visible(e)&&!e.disabled,'control unavailable');e.click()};
const tool=name=>[...q('#seModelWheel').querySelectorAll('.se-wheel-tool')].find(b=>b.textContent.trim()===name);
function run(){
 const ws=window.SWYRL_ENGINE_WORKSPACES;
 req(generated,'generation test did not complete');
 req(typeof ws?.loadStandaloneModel==='function','native model loader absent');
 click(q('#seModelWheelLaunch'));
 for(const a of q('#seModelWheel .se-wheel-stage')?.getAnimations()||[])a.finish();
 click(q('#seModelWheel [data-family="Studio"]'));
 click(q('#seModelWheel .se-wheel-page'));
 click(tool('Model Forge'));
 const d=q('#seModelForge'),input=d?.querySelector('textarea'),bubble=q('#seModelForgeBubble');
 req(q('#seModelWheel').hidden&&visible(d)&&input,'dialog did not replace wheel');
 const original=input.value;input.value='{"parts":[]}';
 click(d.querySelector('[aria-label="Minimize Model Forge"]'));
 req(!visible(d)&&visible(bubble),'minimize failed');
 const before=bubble.getBoundingClientRect();
 const x=before.left+before.width/2,y=before.top+before.height/2;
 for(const [type,dx,dy] of [['pointerdown',0,0],['pointermove',-75,35],['pointerup',-75,35]])bubble.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:91,button:0,clientX:x+dx,clientY:y+dy}));
 const after=bubble.getBoundingClientRect();
 req(Math.abs(after.left-before.left)>20,'pointer movement failed');
 // Reset the drag latch before testing keyboard/click restoration.
 bubble.dispatchEvent(new PointerEvent('pointercancel',{pointerId:91,bubbles:true}));
 // Pointer handlers use real capture, so keyboard activation tests restore;
 // physical drag is checked separately by a browser pointer driver.
 click(bubble);
 req(visible(d)&&!visible(bubble)&&input.value==='{"parts":[]}','restore lost source');
 input.value=original;
 click(d.querySelector('[aria-label="Minimize Model Forge"]'));
 req(visible(bubble)&&before.width>=44&&before.height>=44,'bubble too small');
 click(q('#seModelWheelLaunch'));
 req(!visible(bubble)&&!q('#seModelWheel').hidden,'bubble obstructs wheel');
 click(q('#seModelWheel .se-wheel-hub'));
 req(visible(bubble),'bubble not restored after wheel closes');
 if(innerWidth>=1000)click(bubble);
 const note=document.createElement('div');note.textContent='MODEL FORGE QA · native generate/revise/reject · dialog/minimize/drag/restore PASS';
 Object.assign(note.style,{position:'fixed',left:'8px',top:'8px',zIndex:'2147483000',background:'#221935',color:'#fff',padding:'7px',font:'12px system-ui',pointerEvents:'none'});
 document.body.append(note);
}

let generated=false;
function testGeneration(){
 const ws=window.SWYRL_ENGINE_WORKSPACES,hub=q('#projectHub');
 req(ws?.modelerActive?.()&&typeof ws.loadStandaloneModel==='function','native Model Studio unavailable at startup');
 const blank={schema:'swyrl-model-atelier-v1',name:'QA empty draft',parts:[],meshGroups:[],references:[],poseFrames:[],poseNeutral:{},editedAt:'local'};
 req(ws.loadStandaloneModel(blank),'native blank draft failed');
 hub.classList.remove('show');
 try{
  click(q('#seModelWheelLaunch'));
  for(const a of q('#seModelWheel .se-wheel-stage')?.getAnimations()||[])a.finish();
  click(q('#seModelWheel [data-family="Studio"]'));click(q('#seModelWheel .se-wheel-page'));click(tool('Model Forge'));
  const d=q('#seModelForge'),input=d.querySelector('textarea'),status=d.querySelector('[role="status"]');
  const generate=[...d.querySelectorAll('button')].find(b=>b.textContent==='Generate');
  const source=JSON.stringify({name:'Forge QA',parts:[{kind:'sphere',name:'QA sphere',position:[0,1.5,0],scale:[.3,.3,.3]},{kind:'topologyMesh',name:'QA mesh',topologyMesh:{positions:[0,0,0,1,0,0,0,1,0],indices:[0,1,2],uvs:[0,0,1,0,0,1]}}]});
  input.value=source;click(generate);
  req(status.dataset.error==='false'&&ws.scratchModel().parts.length===2,'generation failed: '+status.textContent);
  req(ws.scratchModel().parts[1].topologyMesh.indices.length===3,'indexed geometry not loaded');
  const before=JSON.stringify(ws.scratchModel());
  input.value='{"parts":[]}';click(generate);
  req(status.dataset.error==='true'&&JSON.stringify(ws.scratchModel())===before,'invalid input replaced valid draft');
  input.value=JSON.stringify({name:'Forge QA revision',parts:[{kind:'box',name:'QA replacement'}]});click(generate);
  req(status.dataset.error==='false'&&ws.scratchModel().parts.length===1&&ws.scratchModel().parts[0].kind==='box','replacement failed: '+status.textContent);
  click(d.querySelector('[aria-label="Close Model Forge"]'));
  req(ws.loadStandaloneModel(blank),'QA scratch cleanup failed');
  generated=true;
 }finally{hub.classList.add('show')}
}
document.addEventListener('click',e=>{
 if(generated||!e.target?.closest?.('#se236StarterTab-models'))return;
 try{testGeneration()}catch(err){setTimeout(()=>{throw err},0)}
},true);

let started=false;
document.addEventListener('click',e=>{
 if(started||!e.target?.closest?.('[data-se556-view]'))return;
 started=true;
 const trigger=()=>{if(q('#se552UVHost'))return false;try{run()}catch(e){setTimeout(()=>{throw e},0)}return true};
 setTimeout(()=>{if(trigger())return;const ob=new MutationObserver(()=>{if(trigger())ob.disconnect()});ob.observe(document.body,{childList:true,subtree:true});setTimeout(()=>ob.disconnect(),10000)},0);
},true);
})();