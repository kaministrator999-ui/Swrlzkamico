#!/usr/bin/env python3
"""Apply the combined character inventory to the exact R07 integrated overlay."""
from pathlib import Path
import argparse,hashlib,shutil
R07='96a6b5eecacc5fa70399c0631be3689e6eee2c06747264222244b622369eb9ff'
MODULE='swrlz-engine-v11.552.js'
def patch_runtime(src):
    a='// Lanternreach VR spatial R07. Only the native Lanternreach Play session owns this UI.'
    b='function ef194MoveCamera(immediate=false){'
    assert src.count(a)==src.count(b)==1
    i=src.index(a);j=src.index(b,i)
    previous=src[i:j]
    assert 'EF639_QUADRANTS' in previous and 'ef639SpatialHit' in previous
    out=src[:i]+Path(__file__).with_name('lanternreach_vr_spatial_r08.js').read_text()+'\n'+src[j:]
    before='se191XRRenderFrame();se181XRRender();se192VRFrame();se193XRFrame();renderer.render(scene,camera);'
    after='se191XRRenderFrame();se181XRRender();if(!ef639RenderOwnedFrame(ef194.session)){se192VRFrame();se193XRFrame()}renderer.render(scene,camera);'
    assert out.count(before)==1
    return out.replace(before,after,1)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert not a.output.exists() and a.input.resolve()!=a.output.resolve()
    assert hashlib.sha256((a.input/MODULE).read_bytes()).hexdigest()==R07
    shutil.copytree(a.input,a.output)
    j=a.output/MODULE;j.write_text(patch_runtime(j.read_text()))
    for n in ('index.html','modeler.html',MODULE):
        q=a.output/n;print(n,hashlib.sha256(q.read_bytes()).hexdigest(),len(q.read_bytes()))
