#!/usr/bin/env python3
"""Add the session-owned original Lanternreach sky to a compatible staged overlay.
Only the runtime changes; versioning and release integration belong to the final combined checkpoint.
"""
from pathlib import Path
import argparse,shutil
ROOT=Path(__file__).resolve().parent
MODULE='swrlz-engine-v11.552.js'
ANCHOR=" const group=new THREE.Group();group.name='Emberfall · transient Play visuals';scene.add(group);"
MARKER='function efLanternreachDuskSky(THREE){'
HOOK='\n if(lanternreach)efInstallLanternreachDuskSky(group);'
def patch_runtime(runtime):
    if MARKER in runtime: raise ValueError('Skybox already installed')
    if runtime.count(ANCHOR)!=1: raise ValueError('Lanternreach play group anchor changed')
    start='function ef194FrameMap(overview=false){'
    if runtime.count(start)!=1: raise ValueError('Lanternreach framing anchor changed')
    source=(ROOT/'lanternreach_skybox.js').read_text()
    runtime=runtime.replace(start,source+'\n'+start,1).replace(ANCHOR,ANCHOR+HOOK,1)
    return runtime
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    assert a.source.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.source,a.output)
    mod=a.output/MODULE;mod.write_text(patch_runtime(mod.read_text()))
if __name__=='__main__':main()
