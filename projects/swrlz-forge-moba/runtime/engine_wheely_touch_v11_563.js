/* SE565: drag the workspace launcher with mouse/touch/pen; isolate fixed Chat and crown touch activation. */
(()=> {
  if(location.origin!=="https://swrlz-engine.duckdns.org")return;
  const selector="#swWheelyLaunch:not(.sw-away),#seChatToggle,#seModelWheelLaunch";
  const get=e=>e.target instanceof Element?e.target.closest(selector):null;
  let pending=null,last=null;
  const clamp=(v,max)=>Math.max(0,Math.min(v,Math.max(0,max)));
  function place(b,x,y){
    const r=b.getBoundingClientRect();
    if(!r.width||!r.height)return;
    b.style.setProperty('--se565-x',clamp(x,innerWidth-r.width)+'px');
    b.style.setProperty('--se565-y',clamp(y,innerHeight-r.height)+'px');
    b.dataset.se565Positioned='true';
  }
  window.addEventListener('resize',()=>{
    const b=document.querySelector('#swWheelyLaunch[data-se565-positioned]');
    if(b){const r=b.getBoundingClientRect();place(b,r.left,r.top);}
  });
  const trace=[];
  const note=(event,detail={})=>{trace.push({event,...detail,at:Math.round(performance.now())});if(trace.length>32)trace.shift()};
  window.SWYRL_ENGINE_LAUNCHER_INPUT_564=Object.freeze({inspect:()=>trace.map(x=>({...x}))});
  function consume(e){if(e.cancelable)e.preventDefault();e.stopImmediatePropagation()}
  window.addEventListener("pointerdown",e=>{
    // A new physical gesture always supersedes the previous compatibility click.
    last=null;
    if(!e.isPrimary||e.button!==0)return;
    const b=get(e);if(!b||b.disabled||b.closest("[inert]"))return;
    const draggable=b.id==='swWheelyLaunch';
    if(!draggable&&e.pointerType!=="touch")return;
    const r=b.getBoundingClientRect();
    pending={b,id:e.pointerId,x:e.clientX,y:e.clientY,left:r.left,top:r.top,moved:false,draggable};note("down",{id:b.id});
    if(draggable)try{b.setPointerCapture(e.pointerId)}catch{}
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointermove",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    if(Math.hypot(e.clientX-pending.x,e.clientY-pending.y)>12)pending.moved=true;
    if(pending.draggable&&pending.moved){pending.b.dataset.se565Dragging='true';place(pending.b,pending.left+e.clientX-pending.x,pending.top+e.clientY-pending.y);}
    consume(e);
  },{capture:true,passive:false});
  window.addEventListener("pointercancel",e=>{
    if(pending?.id===e.pointerId){note("cancel",{id:pending.b.id});delete pending.b.dataset.se565Dragging;pending=null;}
  },true);
  window.addEventListener("pointerup",e=>{
    if(!pending||e.pointerId!==pending.id)return;
    const p=pending;pending=null;
    delete p.b.dataset.se565Dragging;
    consume(e);
    const target=document.elementFromPoint(e.clientX,e.clientY);
    // The button may disappear or be covered when activation opens a panel.
    // Suppress the subsequent trusted compatibility click by gesture, not by
    // the (possibly changed) DOM target. A new pointerdown clears this guard.
    last={id:p.id,x:e.clientX,y:e.clientY,at:performance.now()};
    if(p.draggable&&p.moved){place(p.b,p.left+e.clientX-p.x,p.top+e.clientY-p.y);note("drag",{id:p.b.id});return;}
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
