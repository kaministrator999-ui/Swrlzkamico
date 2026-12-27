#!/usr/bin/env python3
"""Compose verified R10 camera, B14 texture R03 and studio context R01 only; never stage production."""
import argparse, hashlib, json, subprocess, tempfile, sys
from pathlib import Path
from patch_lanternreach_vr_camera_r10 import patch_runtime as camera
from patch_studio_context_r01 import patch_runtime as studio, patch_html

SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE='901959472dd48d561062dac7f5117db59a7e7de8'
JS='swrlz-engine-v11.552.js'
PINS={
    'index.html':'d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96',
    'modeler.html':'d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96',
    JS:'7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482',
    'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a',
    'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2',
    'assets/models/webxr-touch-v3/left.json':'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7',
    'assets/models/webxr-touch-v3/right.json':'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8',
    'assets/models/webxr-touch-v3/LICENSE.md':'463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
CAMERA='f32ede479852c7d9dc57e02fdf300f7ed612c1e685343321019869b4e2949a71'
TEXTURE='a5ebd5cd3ac754f84f58ed06b63c349db0ef23ea381cbd467d9c6ad11af426c3'
VR_COMBINED='a4ed94dee1e99c87de1ce4c58da6aba96cd396820f2924076a5f434b4655918a'
STUDIO='692cd0f6c51b953a18f5e50d8d3b3cc6c28487bafaa576560d7b8f3d4d19e8f2'
HTML='90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3'
FINAL='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
HERE=Path(__file__).resolve().parent
def texture(raw):
    with tempfile.TemporaryDirectory() as work:
        a,b=Path(work)/'in.js',Path(work)/'out.js';a.write_bytes(raw)
        subprocess.run([sys.executable,str(HERE/'patch_lanternreach_b14_arrival_texture_r03.py'),str(a),str(b),SHA(raw)],check=True)
        return b.read_bytes()
def cam(raw):return camera(raw.decode()).encode()
def context(raw):return studio(raw.decode()).encode()
def page(raw):return patch_html(raw.decode()).encode()
def store(root, files):
    m={'schema':'lanternreach-r10-r03-context-r01-review-v1','qaOnly':True,'deploymentApproved':False,'base':BASE,'assets':{}}
    for rel,data in files.items():
        dest=root/'overlay'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        m['assets'][rel]={'sha256':SHA(data),'bytes':len(data)}
    (root/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    return m
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=HERE.parent/'.deploy/engine-runtime/payload/overlay');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    base=a.base.resolve();out=a.output.resolve()
    assert not out.exists() and not out.is_relative_to(base.parent.parent.parent) and '.deploy' not in out.parts
    raw={r:(base/r).read_bytes() for r in PINS}
    assert all(SHA(raw[r])==v for r,v in PINS.items())
    old=raw[JS]; c=cam(old); t=texture(old); s=context(old)
    assert (SHA(c),SHA(t),SHA(s))==(CAMERA,TEXTURE,STUDIO)
    vr=texture(c)
    assert SHA(vr)==VR_COMBINED and cam(t)==vr
    combined=context(vr)
    # All three transformations commute in both opposing orders and on either preceding
    # transformation. Each patch therefore retains the other exact byte edits.
    assert context(c)==cam(s) and context(t)==texture(s)
    assert combined==texture(cam(s))==cam(texture(s))==texture(context(c))==cam(context(t))
    assert SHA(combined)==FINAL
    pages={r:page(raw[r]) for r in ('index.html','modeler.html')}
    assert all(SHA(v)==HTML for v in pages.values()) and pages['index.html']==pages['modeler.html']
    with tempfile.TemporaryDirectory() as w:
        w=Path(w)
        store(w/'camera',dict(raw,**{JS:c}))
        store(w/'studio',dict(raw,**pages,**{JS:s}))
        # Actual prior source contracts run unmodified on their original inputs.
        for test,root in [('test_lanternreach_vr_camera_r10.py','camera'),('test_studio_context_r01.py','studio')]:
            subprocess.run([sys.executable,str(HERE/test),str(base),str(w/root)],check=True)
        (w/'camera.js').write_bytes(c)
        subprocess.run([sys.executable,str(HERE/'test_lanternreach_b14_arrival_texture_r03.py'),str(w/'camera.js'),str(HERE/'patch_lanternreach_b14_arrival_texture_r03.py'),CAMERA],check=True)
        # Apply original studio source guard directly to the already-verified camera+texture
        # input. This checks the actual cumulative runtime's account authority and menu scope.
        vrbase=w/'vrbase'
        for r,b in dict(raw,**{JS:vr}).items():
            q=vrbase/r;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
        store(w/'cumulative',dict(raw,**pages,**{JS:combined}))
        subprocess.run([sys.executable,str(HERE/'test_studio_context_r01.py'),str(vrbase),str(w/'cumulative')],check=True)
    m=store(out,dict(raw,**pages,**{JS:combined}))
    print(json.dumps(m,indent=2))
if __name__=='__main__':main()
