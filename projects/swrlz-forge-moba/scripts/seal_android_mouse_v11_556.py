#!/usr/bin/env python3
"""Reseal the complete native §E chain with the Android Bluetooth mouse gizmo hotfix.

Preserves every earlier patch and base checksum. The canonical release stays
v11.552 (compatible hotfix) because existing static delivery uses this bundle
name and production requests are already pinned to that interface.
"""
import base64
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from build_space import load_patch

MANIFEST=ROOT/'source-manifest.json'
PATCH='patches/v11_558_touch_capability_pointer_lock_guard.py'
PREVIOUS='patches/v11_557_mouse_drag_origin_guard.py'
NAME='§wyrl§ Engine v11.552 Android desktop-site mouse pointer-lock hotfix'

def main():
    m=json.loads(MANIFEST.read_text(encoding='utf8'))
    patches=m['patches']
    assert PREVIOUS in patches
    assert patches[-1] in (PREVIOUS,PATCH), 'Unexpected end of patch lineage'
    if PATCH in patches:
        assert patches[-1]==PATCH
        ordered=patches
    else:
        assert patches[-1]==PREVIOUS
        ordered=[*patches,PATCH]
    packed=''.join((ROOT/item).read_text(encoding='utf8').strip() for item in m['chunks'])
    base=gzip.decompress(base64.b64decode(packed))
    assert len(base)==m['baseBytes']
    assert hashlib.sha256(base).hexdigest()==m['baseSha256']
    html=base.decode('utf8')
    for rel in ordered:
        html=load_patch(ROOT/rel)(html)
    assert html.count('Android Bluetooth mouse: preserve stable absolute pointer coordinates.')==1
    assert html.count('if(!atelierMeshDrag)atelierMeshGizmoBuild();')==1
    assert html.count('SWYRL_ENGINE_MOUSE_DELTA_DIAGNOSTICS')==1
    assert html.count('SWYRL_ENGINE_POINTER_DEVICE_DIAGNOSTICS')==1
    assert html.count('function atelierDesktopTouchCapable(){')==1
    assert html.count('When Android transfers')==0
    data=html.encode('utf8')
    m['patches']=ordered
    m['finalBytes']=len(data)
    m['finalSha256']=hashlib.sha256(data).hexdigest()
    m['name']=NAME
    m['finalArtifact']='swyrl_engine_v11_552.html'
    MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('SE558_DESKTOP_SITE_MOUSE_HOTFIX_SEALED',len(ordered),m['finalBytes'],m['finalSha256'],flush=True)

if __name__=='__main__':
    main()
