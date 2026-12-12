/* SE563: isolate only the two floating editor launchers from canvas touch input.
   Native mouse/keyboard activation and wheel drag behavior remain unchanged. */
(()=> {
  if(location.origin!=="https://swrlz-engine.duckdns.org")return;
  const selector="#swWheelyLaunch:not(.sw-away),#seChatToggle";
  const get=e=>e.target instanceof Element?e.target.closest(selector):null;
  let pending=null,last=null;
  function consume(e){if(e.cancelable)e.preventDefault();e.stopImmediatePropagation()}
  window.addEventListener("pointerdown",e=>{
    if(e.pointerType!=="touch"||!e.isPrimary)return;
    const b=get(e);if(!b||b.disabled||b.closest("[inert]"))return;
    pending={b,id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointermove",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    if(Math.hypot(e.clientX-pending.x,e.clientY-pending.y)>12)pending.moved=true;
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointercancel",e=>{
    if(pending?.id===e.pointerId)pending=null;
  },true);
  window.addEventListener("pointerup",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    const p=pending;pending=null;
    consume(e);
    const target=document.elementFromPoint(e.clientX,e.clientY);
    if(p.moved||Math.hypot(e.clientX-p.x,e.clientY-p.y)>12||
       !p.b.isConnected||p.b.disabled||!p.b.contains(target))return;
    last={b:p.b,at:performance.now()};
    p.b.click();
  },{capture:true,passive:false});
  // Android may still synthesize a compatibility click after pointerup.
  window.addEventListener("click",e=>{
    if(!last||!e.isTrusted||performance.now()-last.at>800)return;
    if(last.b.contains(e.target)&&(e.pointerType==="touch"||e.sourceCapabilities?.firesTouchEvents)){
      consume(e);last=null;
    }
  },{capture:true,passive:false});
})();
