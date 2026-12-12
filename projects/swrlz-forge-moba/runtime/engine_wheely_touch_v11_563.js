/* SE563: isolate only the two floating editor launchers from canvas touch input.
   Native mouse/keyboard activation and wheel drag behavior remain unchanged. */
(()=> {
  if(location.origin!=="https://swrlz-engine.duckdns.org")return;
  const selector="#swWheelyLaunch:not(.sw-away),#seChatToggle";
  const get=e=>e.target instanceof Element?e.target.closest(selector):null;
  let pending=null,last=null;
  const trace=[];
  const note=(event,detail={})=>{trace.push({event,...detail,at:Math.round(performance.now())});if(trace.length>32)trace.shift()};
  window.SWYRL_ENGINE_LAUNCHER_INPUT_564=Object.freeze({inspect:()=>trace.map(x=>({...x}))});
  function consume(e){if(e.cancelable)e.preventDefault();e.stopImmediatePropagation()}
  window.addEventListener("pointerdown",e=>{
    // A new physical gesture always supersedes the previous compatibility click.
    last=null;
    if(e.pointerType!=="touch"||!e.isPrimary)return;
    const b=get(e);if(!b||b.disabled||b.closest("[inert]"))return;
    pending={b,id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};note("down",{id:b.id});
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointermove",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    if(Math.hypot(e.clientX-pending.x,e.clientY-pending.y)>12)pending.moved=true;
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointercancel",e=>{
    if(pending?.id===e.pointerId){note("cancel",{id:pending.b.id});pending=null;}
  },true);
  window.addEventListener("pointerup",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    const p=pending;pending=null;
    consume(e);
    const target=document.elementFromPoint(e.clientX,e.clientY);
    // The button may disappear or be covered when activation opens a panel.
    // Suppress the subsequent trusted compatibility click by gesture, not by
    // the (possibly changed) DOM target. A new pointerdown clears this guard.
    last={id:p.id,x:e.clientX,y:e.clientY,at:performance.now()};
    if(p.moved||Math.hypot(e.clientX-p.x,e.clientY-p.y)>12||
       !p.b.isConnected||p.b.disabled||!p.b.contains(target)){note("reject",{id:p.b.id,target:target?.id||target?.className?.toString().slice(0,80)});return;}
    note("activate",{id:p.b.id});
    p.b.click();
  },{capture:true,passive:false});
  // Android may still synthesize a compatibility click after pointerup.
  window.addEventListener("click",e=>{
    if(!last||!e.isTrusted||performance.now()-last.at>800)return;
    if(e.pointerType==="touch"||e.sourceCapabilities?.firesTouchEvents||
       (e.detail>0&&Math.hypot(e.clientX-last.x,e.clientY-last.y)<25)){
      note("compat-click",{target:e.target?.id||e.target?.className?.toString().slice(0,80)});
      consume(e);last=null;
    }
  },{capture:true,passive:false});
})();
