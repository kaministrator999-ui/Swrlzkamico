"""§E v11.558: never pointer-lock a gizmo on touch-capable hardware.

Root cause: Android Chrome's "Desktop site" may advertise a desktop UA,
bypassing v11.556/557 Android-only guards. Chrome's native "To show your
cursor, switch tabs or go back" overlay proves pointer lock was requested.
Preserve desktop pointer-lock on mouse-only machines and untouched touch input.
"""
def one(html, old, new):
    n=html.count(old)
    assert n==1, ('se558 anchor changed',old[:140],n)
    return html.replace(old,new,1)

def apply(html):
    detector="""// §E: device capabilities, not UA alone (Chrome Desktop site can spoof UA).
function atelierDesktopTouchCapable(){
 const n=typeof navigator==='undefined'?{}:navigator;
 const platform=(n.userAgent||'')+' '+(n.platform||'')+' '+(n.userAgentData?.platform||'');
 if(/Android|iPad|iPhone|iPod/i.test(platform)||n.userAgentData?.mobile===true)return true;
 if(Number(n.maxTouchPoints)>0||Number(n.msMaxTouchPoints)>0)return true;
 try{
  if(typeof matchMedia==='function'&&
     (matchMedia('(any-pointer: coarse)').matches||matchMedia('(pointer: coarse)').matches))
   return true;
 }catch(_){}
 return typeof window!=='undefined'&&'ontouchstart' in window;
}
window.SWYRL_ENGINE_POINTER_DEVICE_DIAGNOSTICS=Object.freeze({
 status:()=>({touchCapable:atelierDesktopTouchCapable(),
  pointerLocked:document.pointerLockElement===renderer?.domElement})
});
"""
    html=one(html,
        'function atelierDesktopBegin(e,kind=\'object\'){',
        detector+'function atelierDesktopBegin(e,kind=\'object\'){')
    # On a touchscreen phone with a Bluetooth mouse, pointer capture works
    # without pointer lock. This also covers spoofed Desktop-site user agents.
    html=one(html,
        " // Android Bluetooth mouse: preserve stable absolute pointer coordinates.\n if(typeof navigator!=='undefined'&&/Android/i.test(navigator.userAgent||''))return;",
        " // Never pointer-lock the gizmo on a touch-capable device.\n if(atelierDesktopTouchCapable())return;")
    # v11.557's virtual mouse-delta normalizer must run on the same devices,
    # otherwise Desktop-site spoofing would bypass its warp correction too.
    html=one(html,
        " if(e.pointerType==='mouse'&&typeof navigator!=='undefined'&&\n    /Android/i.test(navigator.userAgent||'')){",
        " if(e.pointerType==='mouse'&&atelierDesktopTouchCapable()){")
    assert html.count('function atelierDesktopTouchCapable(){')==1
    assert html.count('SWYRL_ENGINE_POINTER_DEVICE_DIAGNOSTICS')==1
    return html
