#!/usr/bin/env python3
"""Replace only the R01 spatial UI module; preserve R01 camera/hooks, 2D and assets."""
from pathlib import Path
import argparse,shutil,hashlib
def patch_runtime(src):
    a='// Lanternreach VR spatial R01. Only the native Lanternreach Play session owns this UI.'
    b='function ef194MoveCamera(immediate=false){'
    assert src.count(a)==1 and src.count(b)==1
    i=src.index(a);j=src.index(b,i)
    prev=src[i:j]
    assert 'window.SWYRL_ENGINE_LANTERNREACH_VR=Object.freeze' in prev and 'ef639DrawPanel' in prev
    module=Path(__file__).with_name('lanternreach_vr_spatial_r02.js').read_text()
    return src[:i]+module+'\n'+src[j:]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert a.input.resolve()!=a.output.resolve() and not a.output.exists();shutil.copytree(a.input,a.output)
    j=a.output/'swrlz-engine-v11.552.js';j.write_text(patch_runtime(j.read_text()))
    for n in ('index.html','modeler.html','swrlz-engine-v11.552.js'):
        q=a.output/n;print(n,hashlib.sha256(q.read_bytes()).hexdigest(),len(q.read_bytes()))
