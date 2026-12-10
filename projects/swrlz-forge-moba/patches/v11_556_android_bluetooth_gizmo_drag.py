"""§E candidate v11.556: prevent Android Bluetooth mouse gizmo jumps.

Add this patch to the ordered source manifest only as part of a properly
resealed release. It does not change scene data or camera orbit/zoom/pan.
"""
from pathlib import Path

def one(src: str, old: str, new: str) -> str:
    count = src.count(old)
    assert count == 1, (old[:120], count)
    return src.replace(old, new, 1)

def apply(html: str) -> str:
    # Android's hardware-mouse pointer lock can switch client coordinates in
    # the middle of the initial drag. Standard pointer capture (already set
    # by the native gizmo) is sufficient and keeps absolute clientX/Y stable.
    html = one(
        html,
        " if(!atelierDesktopLockSupported())return;\n try{",
        " // Android Bluetooth mouse: preserve stable absolute pointer coordinates.\n"
        " if(typeof navigator!=='undefined'&&/Android/i.test(navigator.userAgent||''))return;\n"
        " if(!atelierDesktopLockSupported())return;\n try{",
    )

    # Selecting an axis must not dispose/recreate the active gizmo while the
    # pointer is captured. Rebuild normally after pointer-up/commit.
    start='function atelierMeshToolbarRefresh(){'
    end='function atelierMeshPrimitiveDensityGeometry('
    assert html.count(start)==1 and html.count(end)==1, 'Mesh-toolbar source anchors changed'
    left=html.index(start)
    right=html.index(end,left)
    section=html[left:right]
    target='atelierMeshGizmoBuild();'
    assert section.count(target)==1, (
        'Unexpected gizmo rebuild location',
        section[-1100:],
    )
    section=section.replace(target,'if(!atelierMeshDrag)atelierMeshGizmoBuild();',1)
    html=html[:left]+section+html[right:]
    return html
