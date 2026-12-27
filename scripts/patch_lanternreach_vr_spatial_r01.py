#!/usr/bin/env python3
"""Compose only source deltas onto the held native game runtime. No deploy/staging."""
import argparse, hashlib, pathlib, shutil
P=pathlib.Path
def once(src,a,b):
    assert src.count(a)==1, repr(a[:180])+' count='+str(src.count(a))
    return src.replace(a,b,1)
def patch_runtime(s):
    here=P(__file__).resolve().parent
    s=once(s,'function ef194MoveCamera(immediate=false){',(here/'lanternreach_vr_spatial_r01.js').read_text()+'\nfunction ef194MoveCamera(immediate=false){')
    s=once(s,'s.xrRig.position.copy(desired);\n  s.xrRig.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(desired,new THREE.Vector3(p.x,p.y+.5,p.z),new THREE.Vector3(0,1,0)));','const gameFrame=s.lanternreach?ef639VRBasics(s):null;\n  s.xrRig.position.copy(gameFrame?.eye||desired);\n  if(gameFrame)s.xrRig.quaternion.copy(gameFrame.q);else s.xrRig.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(desired,new THREE.Vector3(p.x,p.y+.5,p.z),new THREE.Vector3(0,1,0)));')
    s=once(s,'if(pose&&!s.xrRestPose){','if(pose&&s.xrRestPose?.space!==space)s.xrRestPose=null;\n  if(pose&&!s.xrRestPose){')
    s=once(s,'  if(pose&&s.xrRestPose?.space!==space)s.xrRestPose=null;\n  if(s.xrRestPose){','  if(s.xrRestPose){')
    s=once(s,'function ef194ReleaseCameraRig(s){\n if(!s?.xrRig)return;', 'function ef194ReleaseCameraRig(s){\n if(!s?.xrRig)return;\n ef639ReleaseSpatial(s);s.xrRestPose=null;')
    s=once(s,'function se192Select(record){if(ef194.session){const hit=se192Raycast(record);','function se192Select(record){if(ef194.session){if(ef639SpatialSelect(ef194.session,record))return;const hit=se192Raycast(record);')
    s=once(s,'if(ef194.session){se192PanelsVisible(false);for(const record of se181XR.controllers)', 'if(ef194.session){se192PanelsVisible(false);if(ef639XRFrame(ef194.session))return;for(const record of se181XR.controllers)')
    s=once(s,'se181XR.frames++;if(!se181XR.viewerAnchored','se181XR.frames++;if(ef194.session?.lanternreach)return;if(!se181XR.viewerAnchored')
    s=once(s,'se191XR.lastFrameAt=performance.now();const pose=se191XRHeadPose();','se191XR.lastFrameAt=performance.now();if(ef194.session?.lanternreach){if(se191XR.beacon)se191XR.beacon.visible=false;if(se181XR.exitPanel)se181XR.exitPanel.visible=false;return;}const pose=se191XRHeadPose();')
    s=once(s,"  const pos=s.hero.position;\n  let dx=(ef194.down.has('d')","  const pos=s.hero.position,spatialModal=ef639VRModal(s);\n  let dx=spatialModal?0:(ef194.down.has('d')")
    s=once(s,"  let dz=(ef194.down.has('s')","  let dz=spatialModal?0:(ef194.down.has('s')")
    s=once(s,'  const stick=ef194StickInput();','  const stick=spatialModal?null:ef194StickInput();')
    s=once(s,'  if(!dx&&!dz&&s.target){','  if(!spatialModal&&!dx&&!dz&&s.target){')
    return s
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=P);p.add_argument('--output',required=True,type=P);a=p.parse_args()
    assert a.input.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.input,a.output)
    j=a.output/'swrlz-engine-v11.552.js';j.write_text(patch_runtime(j.read_text()))
    for f in ['index.html','modeler.html','swrlz-engine-v11.552.js']:
        x=a.output/f;print(f,hashlib.sha256(x.read_bytes()).hexdigest(),len(x.read_bytes()))
