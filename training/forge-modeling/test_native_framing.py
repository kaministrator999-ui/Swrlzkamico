"""Use the actual capture hook to verify envelope fitting and restore the editor camera."""
import subprocess
import unittest
from swrlz_native_worker import CAPTURE_PROBE,has_portrait


class NativeFraming(unittest.TestCase):
    def test_generated_portrait_gate(self):
        self.assertTrue(has_portrait([dict(id='face',group='Fine Anatomy')]))
        self.assertFalse(has_portrait([dict(id='face',group='Clock')]))

    def test_projected_envelope(self):
        body=CAPTURE_PROBE.split(" captureFrame:",1)[1].split("\n }),\n textureStatus:",1)[0]+"\n })"
        code="""
const assert=require('node:assert/strict');
const V=()=>({
  fromBufferAttribute(pts,j){[this.x,this.y]=pts[j];return this;},
  applyMatrix4(){return this},project(){return this}
});
function mesh(id,pts,visible=true){
  pts.count=pts.length;
  return {isMesh:true,visible,userData:{atelierId:id},position:{clone:V},geometry:{attributes:{position:pts}}};
}
const face=mesh('face',[[-.04,.22],[.04,.33]]);
const boots=mesh('boots',[[-.11,-.52],[.12,-.5]]);
const blade=mesh('blade',[[-.15,-.2],[.8,.2]]);
const modelRoot2={children:[face,boots,blade,mesh('hidden',[[-50,-50]],false)]};
const camera=()=>({
 projectionMatrix:{clone(){return {makeScale(s){this.s=s;return this},setPosition(x,y){this.x=x;this.y=y}}},
                   premultiply(m){this.crop=m}},
 projectionMatrixInverse:{copy(){return this},invert(){}},clone:camera
});
const source=camera();
const shots=[];
function render(s,c){shots.push(c)}
const renderer2={domElement:{toDataURL(){return 'data:image/jpeg;base64,YQ=='},width:800,height:600},
  render,getRenderTarget(){return null}};
const snap=__HOOK__;
async function check(arg,scale,x,y){
  shots.length=0;
  const receipt=snap(.8,arg);
  renderer2.render(modelRoot2,source);
  await receipt;
  assert.equal(shots.at(-1),source);
  assert.equal(renderer2.render,render);
  assert.equal(source.projectionMatrix.crop,undefined);
  if(!arg)return assert.equal(shots.length,1);
  const crop=shots[1].projectionMatrix.crop;
  assert(Math.abs(crop.s-scale)<1e-6);
  assert(Math.abs(crop.x+scale*x)<1e-6 && Math.abs(crop.y+scale*y)<1e-6);
}
(async()=>{
  await check(false);
  await check('body',1.78/.95,.325,-.095);
  blade.visible=false;
  await check('body',1.78/.85,.005,-.095);
  await check(true,1.32/.11,0,.275);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        subprocess.run(["node","-e",code.replace("__HOOK__",body)],check=True,timeout=10)
