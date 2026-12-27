#!/usr/bin/env python3
"""R10: native Lanternreach immersive follow distance only, from sealed R09."""
from pathlib import Path
from hashlib import sha256
import argparse
R09='7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482'
ORIGINAL='const EF639_VR_FRAME=Object.freeze({forward:2.48,rise:4.32,azimuthRatio:.77,aimHeight:.95});'
def patch_runtime(src,scale=1.45):
    assert src.count(ORIGINAL)==1
    # The x/z and rise ratios stay fixed. Preserve gaze angle, focus height and
    # the existing UI depth offset, independent of follow camera distance.
    return src.replace(ORIGINAL,
        'const EF639_VR_FRAME=Object.freeze({forward:'+str(round(2.48*scale,4))+',rise:'+str(round(4.32*scale,4))+',azimuthRatio:.77,aimHeight:.95});',1)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    data=a.input.read_bytes();assert sha256(data).hexdigest()==R09
    a.output.write_text(patch_runtime(data.decode('utf-8')),encoding='utf-8')
