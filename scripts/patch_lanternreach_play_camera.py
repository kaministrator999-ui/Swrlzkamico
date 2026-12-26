#!/usr/bin/env python3
"""Compose an isolated non-XR Lanternreach Play framing adjustment into a staged runtime."""
from pathlib import Path
import argparse, shutil
ROOT = Path(__file__).resolve().parent
MODULE = 'swrlz-engine-v11.552.js'
START = 'function ef194MoveCamera(immediate=false){'
ANCHOR = '\n ef194ReleaseCameraRig(s);\n perspectiveCamera.position.copy(desired);'
HOOK = """
 ef194ReleaseCameraRig(s);
 // XR returned above; adjust only the native Lanternreach Play follow camera.
 if(s.lanternreach){
  const frame=efLanternreachCameraFrame(perspectiveCamera.aspect,s.cameraDistance);
  perspectiveCamera.position.set(p.x+frame.x,p.y+frame.y,p.z+frame.z);
  perspectiveCamera.fov=frame.fov;
  perspectiveCamera.lookAt(p.x,p.y+frame.aimHeight,p.z);
  perspectiveCamera.updateProjectionMatrix();
  perspectiveCamera.updateMatrixWorld(true);
  return;
 }
 perspectiveCamera.position.copy(desired);"""
def patch_runtime(runtime):
    if 'const EF_LANTERNREACH_CAMERA =' in runtime: raise ValueError('Lanternreach camera already installed')
    if runtime.count(START) != 1 or runtime.count(ANCHOR) != 1: raise ValueError('Lanternreach camera anchors changed')
    return runtime.replace(START,(ROOT/'lanternreach_play_camera.js').read_text()+'\n'+START,1).replace(ANCHOR,HOOK,1)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    assert a.source.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.source,a.output)
    js=a.output/MODULE;js.write_text(patch_runtime(js.read_text()))
if __name__=='__main__': main()
