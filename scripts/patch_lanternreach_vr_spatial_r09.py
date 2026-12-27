#!/usr/bin/env python3
"""Enlarge the spatial menus only, on the exact R08 review runtime."""
from pathlib import Path
R08='79ecd3995e274f1281cb4eedbbe676fc8b7aa4b72a5e3b962a77fc8c1ff76791'
MODULE='swrlz-engine-v11.552.js'
# Keep the existing source isolated, preserve every interaction and draw routine.
def patch_runtime(src):
    a='// Lanternreach VR spatial R08. Only the native Lanternreach Play session owns this UI.'
    b='function ef194MoveCamera(immediate=false){'
    assert src.count(a)==src.count(b)==1
    i=src.index(a);j=src.index(b,i)
    old=src[i:j]
    def replace(o,n):
        nonlocal old
        assert old.count(o)==1, o
        old=old.replace(o,n,1)
    replace(a,a.replace('R08','R09'))
    replace('const EF639_CANVAS=Object.freeze({w:1024,h:960,width:2.75,height:2.578125});',
            'const EF639_VR_MENU_SCALE=Object.freeze({panel:1.18,bubble:1.14,hint:1.14,gap:.10,inventoryDepth:2.16});\nconst EF639_CANVAS=Object.freeze({w:1024,h:960,width:2.75*EF639_VR_MENU_SCALE.panel,height:2.578125*EF639_VR_MENU_SCALE.panel});')
    replace('width:3.2,height:2.6666666667,close:', 'width:3.2*EF639_VR_MENU_SCALE.panel,height:2.6666666667*EF639_VR_MENU_SCALE.panel,close:')
    replace("480,120,1.15,.2875,10021)",'480,120,1.15*EF639_VR_MENU_SCALE.bubble,.2875*EF639_VR_MENU_SCALE.bubble,10021)')
    replace("640,106,2.12,.351125,10021)",'640,106,2.12*EF639_VR_MENU_SCALE.hint,.351125*EF639_VR_MENU_SCALE.hint,10021)')
    replace("if(isOpen)place(q.panel.mesh,q.side*(q.id==='inventory'?1.94:1.78),q.id==='inventory'?0:.22,2.42,1);",
            "if(isOpen)place(q.panel.mesh,q.side*(ef639PanelSize(q).width/2+EF639_VR_MENU_SCALE.gap),q.id==='inventory'?0:.22,q.id==='inventory'?EF639_VR_MENU_SCALE.inventoryDepth:2.42,1);")
    replace("else place(q.bubble.mesh,q.side*(n?1.78:1.34),q.row*(n?1.37:.68),n?2.42:1.58,n?1.05:1);",
            "else place(q.bubble.mesh,q.side*(n?1.78:1.40),q.row*(n?1.37:.72),n?2.42:1.58,n?1.05:1);")
    replace('active:true,controllerVisuals:', 'active:true,menuScale:{...EF639_VR_MENU_SCALE},controllerVisuals:')
    return src[:i]+old+src[j:]
