"""Run the native worker's exact texture receipt probe against a simulated streaming queue."""
import subprocess
import unittest

from swrlz_native_worker import CAPTURE_PROBE


class TextureReceipt(unittest.TestCase):
    def test_streaming(self):
        # Keep the test independent of a live renderer. The separate deployment
        # probe still exercises native Chromium and real texture uploads.
        status=CAPTURE_PROBE.split("textureStatus:",1)[1].split("\n});",1)[0].strip()
        code="""
const assert=require('node:assert/strict');
const p={id:'cuirass',uvPaintPNG:'paint',uvPaintSourceW:208,uvPaintSourceH:208};
const model=()=>({parts:[p]});
const texture={isTexture:true,image:{width:1,height:1},version:1};
const props={__version:1,__webglTexture:{}};
const renderer2={properties:{get:()=>props}};
const modelRoot2={children:[{isMesh:true,userData:{atelierId:p.id},material:{map:texture}}]};
const queue={queued:1,decoding:0,failed:0,ready:0,groups:1};
const window={SWYRL_ENGINE_TEXTURE_QUEUE:{inspect:()=>queue}};
const probe=__PROBE__;
const ready=()=>{const q=probe();return q.settled&&q.activeGroups===1&&q.activeUploaded===1&&!q.failed};
assert.equal(ready(),false);
queue.queued=0;queue.decoding=1;
assert.equal(ready(),false);
queue.ready=1;queue.decoding=0;
assert.equal(ready(),false);
texture.image={width:208,height:208};texture.version++;
assert.equal(ready(),false);
props.__version++;
assert.equal(ready(),true);
queue.failed=1;
assert.equal(ready(),false);
delete window.SWYRL_ENGINE_TEXTURE_QUEUE;
assert.equal(ready(),true);
texture.image={width:1,height:1};
assert.equal(ready(),false);
p.uvPaintSourceW=p.uvPaintSourceH=1;
assert.equal(ready(),true);
props.__webglTexture=null;
assert.equal(ready(),false);
"""
        subprocess.run(["node","-e",code.replace("__PROBE__",status)],check=True,timeout=15)


if __name__=="__main__":
    unittest.main()
