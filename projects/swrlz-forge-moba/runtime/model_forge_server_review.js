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
 const note=document.createElement('div');note.textContent='MODEL FORGE QA · native loader present · dialog/minimize/restore/wheel handoff PASS';
 Object.assign(note.style,{position:'fixed',left:'8px',top:'8px',zIndex:'2147483000',background:'#221935',color:'#fff',padding:'7px',font:'12px system-ui',pointerEvents:'none'});
 document.body.append(note);
}
let started=false;
document.addEventListener('click',e=>{
 if(started||!e.target?.closest?.('[data-se556-view]'))return;
 started=true;
 const trigger=()=>{if(q('#se552UVHost'))return false;try{run()}catch(e){setTimeout(()=>{throw e},0)}return true};
 setTimeout(()=>{if(trigger())return;const ob=new MutationObserver(()=>{if(trigger())ob.disconnect()});ob.observe(document.body,{childList:true,subtree:true});setTimeout(()=>ob.disconnect(),10000)},0);
},true);
})();