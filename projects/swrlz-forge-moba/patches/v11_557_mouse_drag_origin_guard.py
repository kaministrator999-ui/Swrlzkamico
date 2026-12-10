"""§E v11.557: stabilize Android Bluetooth mouse drag origin.

When Android transfers a captured mouse between absolute coordinate spaces,
the first pointermove may report a large discontinuity (sometimes 0,0).
Reconstruct each drag from bounded per-event deltas, not the warped absolute
clientX/Y. Keep touch and conventional desktop pointer lock unchanged.
"""
def one(html, old, new):
    count=html.count(old)
    assert count==1, ('mouse origin guard anchor',old[:110],count)
    return html.replace(old,new,1)

def apply(html):
    before="""function atelierDesktopVirtual(e){
 const d=atelierDesktopDrag;
 if(!d||e.pointerId!==d.id||document.pointerLockElement!==renderer?.domElement)
  return e;
"""
    after="""function atelierDesktopVirtual(e){
 const d=atelierDesktopDrag;
 if(!d||e.pointerId!==d.id)return e;
 // Hardware mouse on Android may switch absolute pointer coordinates on
 // capture. Do not interpret a coordinate warp as a model transform.
 if(e.pointerType==='mouse'&&typeof navigator!=='undefined'&&
    /Android/i.test(navigator.userAgent||'')){
  const r=renderer?.domElement?.getBoundingClientRect?.();
  const limit=Math.max(32,Math.min(72,(r?Math.min(r.width,r.height):390)*.13));
  const oldX=Number.isFinite(d.rawX)?d.rawX:d.x;
  const oldY=Number.isFinite(d.rawY)?d.rawY:d.y;
  const valid=Number.isFinite(e.clientX)&&Number.isFinite(e.clientY);
  const rawX=valid?e.clientX:oldX,rawY=valid?e.clientY:oldY;
  const dx=rawX-oldX,dy=rawY-oldY;
  const movedX=Number.isFinite(e.movementX)?e.movementX:0;
  const movedY=Number.isFinite(e.movementY)?e.movementY:0;
  const warpX=!valid||Math.abs(dx)>limit,warpY=!valid||Math.abs(dy)>limit;
  const stepX=warpX?(Math.abs(movedX)<=limit?movedX:0):
    dx===0&&movedX!==0&&Math.abs(movedX)<=limit?movedX:dx;
  const stepY=warpY?(Math.abs(movedY)<=limit?movedY:0):
    dy===0&&movedY!==0&&Math.abs(movedY)<=limit?movedY:dy;
  d.rawX=rawX;d.rawY=rawY;
  d.totalX+=stepX;d.totalY+=stepY;
  d.samples=(d.samples||0)+1;
  if(warpX||warpY)d.warps=(d.warps||0)+1;
  atelierMouseDeltaLast={samples:d.samples,warps:d.warps||0,
   corrected:!!(warpX||warpY),rawDelta:[dx,dy],step:[stepX,stepY]};
  return {pointerId:e.pointerId,pointerType:e.pointerType,button:e.button,
    clientX:d.x+d.totalX,clientY:d.y+d.totalY,cancelable:e.cancelable,
    preventDefault:()=>e.preventDefault()};
 }
 if(document.pointerLockElement!==renderer?.domElement)return e;
"""
    html=one(html,before,after)
    html=one(html,
        "function atelierDesktopVirtual(e){",
        """let atelierMouseDeltaLast={samples:0,warps:0,corrected:false,rawDelta:[0,0],step:[0,0]};
window.SWYRL_ENGINE_MOUSE_DELTA_DIAGNOSTICS=Object.freeze({
 status:()=>({...atelierMouseDeltaLast})
});
function atelierDesktopVirtual(e){""")
    return html
