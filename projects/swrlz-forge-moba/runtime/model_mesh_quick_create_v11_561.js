/* SE561: primary primitive creation in the existing progressive Meshes flyout.
 * Uses the native workshop transaction and the original flyout close handler. */
(function(){
 'use strict';
 const shapes=[
  ['box','Cube','<path d="M32 5 57 19 32 33 7 19Z" fill="#c6b6f4"/><path d="M7 19 32 33 32 59 7 45Z" fill="#8c75c6"/><path d="M32 33 57 19 57 45 32 59Z" fill="#58447f"/><path d="M32 5 57 19V45L32 59 7 45V19Z" fill="none" stroke="#d4c8f4" stroke-width="1.2"/>'],
  ['sphere','Sphere','<defs><radialGradient id="se561SphereGradient" cx="30%" cy="26%" r="74%"><stop stop-color="#d8cafa"/><stop offset=".5" stop-color="#a18ad8"/><stop offset="1" stop-color="#57447c"/></radialGradient></defs><circle cx="32" cy="32" r="25" fill="url(#se561SphereGradient)"/>'],
  ['cylinder','Cylinder','<path d="M10 17V47C10 62 54 62 54 47V17Z" fill="#8c75c6"/><path d="M42 18V55Q54 51 54 47V17Z" fill="#5b4786"/><ellipse cx="32" cy="17" rx="22" ry="10" fill="#c6b6f4"/>'],
  ['cone','Cone','<path d="M32 5 8 48Q32 70 56 48Z" fill="#9b83d0"/><path d="M32 5 32 58Q48 56 56 48Z" fill="#5b4786"/>']
 ];
 let flyout=null,observer=null;
 function populate(){
  if(!flyout?.isConnected||flyout.hidden||flyout.getAttribute('aria-label')!=='Meshes tools'||flyout.querySelector('#se561PrimitiveGrid'))return;
  const title=flyout.querySelector('.se474-flyout-title');if(!title)return;
  const section=document.createElement('section');section.id='se561PrimitiveGrid';section.setAttribute('aria-label','Create mesh');
  const heading=document.createElement('strong');heading.className='se561-heading';heading.textContent='Create mesh';section.append(heading);
  const grid=document.createElement('div');grid.className='se561-shapes';section.append(grid);
  const status=document.createElement('output');status.className='se561-status';status.setAttribute('role','status');status.setAttribute('aria-live','polite');status.hidden=true;
  for(const [kind,name,art] of shapes){
   const button=document.createElement('button');button.type='button';button.dataset.se561Primitive=kind;button.setAttribute('aria-label','Create '+name);button.title='Create '+name;
   button.innerHTML='<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false">'+art+'</svg><span>'+name+'</span>';
   button.addEventListener('click',event=>{
    event.stopPropagation();
    const api=window.SWYRL_ENGINE_MODEL_WORKSHOP;
    if(!api?.create)return;
    if(api.inspect()?.preview?.active){status.hidden=false;status.textContent='Apply or Cancel the current preview first.';return;}
    const result=api.create(kind);
    if(!result?.ok){status.hidden=false;status.textContent=result?.reason||result?.error||'Unable to create mesh.';return;}
    // The native create transaction selects the new object. Keep the inspector
    // optional and close the flyout so the model is immediately visible.
    flyout.querySelector('.se474-flyout-title button')?.click();
    window.SWYRL_ENGINE_MODEL_CAMERA?.frame?.('selected');
   });
   grid.append(button);
  }
  section.append(status);title.after(section);
  window.SWYRL_ENGINE_PROGRESSIVE_RAIL_475?.refresh?.();
 }
 function attach(){
  const next=document.getElementById('se474ToolFlyout');
  if(next===flyout){populate();return;}
  observer?.disconnect();flyout=next;if(!flyout)return;
  observer=new MutationObserver(populate);
  observer.observe(flyout,{childList:true,attributes:true,attributeFilter:['hidden','aria-label']});
  populate();
 }
 function boot(){
  attach();
  new MutationObserver(records=>{
   if(!flyout?.isConnected||records.some(r=>[...r.addedNodes].some(n=>n.nodeType===1&&(n.id==='se474ToolFlyout'||n.querySelector?.('#se474ToolFlyout')))))attach();
  }).observe(document.body,{childList:true,subtree:true});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
