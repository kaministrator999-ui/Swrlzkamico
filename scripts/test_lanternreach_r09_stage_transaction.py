#!/usr/bin/env python3
"""Exact R09 stage/publisher/readback/rollback test on temporary directories, never the server."""
import argparse,contextlib,io,json,os,shutil,tempfile
from pathlib import Path
import ovh_engine_publish as publisher
import verify_and_stage_lanternreach_r09 as stage
from verify_lanternreach_r09_promotion import main as promotion_main
from unittest.mock import patch
def capture(fn):
    b=io.StringIO()
    with contextlib.redirect_stdout(b):fn()
    return b.getvalue()
def run():
    a=argparse.ArgumentParser();a.add_argument('--candidate',type=Path,required=True);a.add_argument('--public',type=Path,required=True);a.add_argument('--menu',type=Path,required=True);args=a.parse_args()
    repo=Path(__file__).resolve().parent.parent;base=repo/'.deploy/engine-runtime/payload';uv=repo/'.deploy/engine-uv/payload/overlay'
    assert os.geteuid()==0,'fixture test runs in isolated root user namespace or temporary GitHub runner'
    result=stage.verify(args.candidate,base,args.public,Path(__file__).with_name('r09-private-native-vr-receipt.json'),args.menu)
    with tempfile.TemporaryDirectory(prefix='r09-isolated-stage-only-') as temp:
        root=Path(temp);fixture=root/'sealed';shutil.copytree(base,fixture)
        publisher.LIVE=root/'live';publisher.HISTORY=root/'history';publisher.RUNTIME_PAYLOAD=fixture
        shutil.copytree(base/'overlay',publisher.LIVE);publisher.HISTORY.mkdir()
        old=stage.read(base/'manifest.json');assets=dict(old['assets'])
        for k,r in old['requiredStarterAssets'].items():
            dst=publisher.LIVE/k;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(uv/k,dst)
            assets[k]={k2:r[k2] for k2 in ('sha256','bytes')}
        (publisher.LIVE/'unrelated-static.txt').write_text('leave alone')
        (publisher.LIVE/publisher.SCOPED).write_text(json.dumps({'assets':assets,'ovhRuntimeOverlay':{'assets':list(stage.BASE)}}))
        env={'GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_REF':'refs/heads/main','GITHUB_SHA':stage.REVIEW_COMMIT,'GITHUB_RUN_ID':'1','R09_STAGE_CONFIRMATION':'true'}
        pre=root/'preflight.txt';pre.write_text('SWRLZ_ENGINE_GATE_OK\n'+capture(publisher.runtime_gate_capabilities))
        original_manifest=(fixture/'manifest.json').read_bytes()
        with patch.dict(os.environ,env):
            try:stage.seal(args.candidate,fixture,result,None)
            except RuntimeError as e:assert 'capability proof' in str(e)
            else:raise AssertionError('stage accepted missing installed capability')
            assert (fixture/'manifest.json').read_bytes()==original_manifest
            stage.seal(args.candidate,fixture,result,pre)
        m=stage.read(fixture/'manifest.json');assert m['qaOnly'] is False and m['vrInventoryR09']['deploymentApproved'] is True
        stage.disk(fixture,stage.NEW)
        # Test only: root publisher points at the temporary live directory.
        # Actual asset bytes and manifest hashes remain exact; no real server path is accessed.
        m['target']=str(publisher.LIVE);(fixture/'manifest.json').write_text(json.dumps(m))
        def verify(phase,log):
            with patch('sys.argv',['verify','--manifest',str(fixture/'manifest.json'),'--phase',phase,'--log',str(log)]):promotion_main()
        verify('preflight',pre)
        receipt=root/'deploy.txt';receipt.write_text(capture(publisher.deploy_runtime));verify('readback',receipt)
        post=root/'postcheck.txt';post.write_text('SWRLZ_ENGINE_GATE_OK\n'+capture(publisher.runtime_gate_capabilities));verify('postcheck',post)
        assert (publisher.LIVE/'unrelated-static.txt').read_text()=='leave alone'
        assert all(stage.rec(publisher.LIVE/k)==r for k,r in stage.NEW.items())
        publisher.rollback()
        rb=root/'rollback.txt';rb.write_text('SWRLZ_ENGINE_GATE_OK\n'+capture(publisher.runtime_gate_capabilities));verify('rollback',rb)
        assert all(stage.rec(publisher.LIVE/k)==r for k,r in stage.BASE.items())
        assert not any((publisher.LIVE/k).exists() for k in publisher.RUNTIME_CONTROLLERS)
        assert (publisher.LIVE/'unrelated-static.txt').read_text()=='leave alone'
        print('PASS EXACT R09 ISOLATED STAGE, EIGHT-ASSET READBACK, PRIOR FIVE-ASSET ROLLBACK; NO SERVER CHANGE')
if __name__=='__main__':run()
