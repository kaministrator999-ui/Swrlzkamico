#!/usr/bin/env python3
"""Exercise exact pinned optional assets, old live preservation and atomic rollback locally."""
import contextlib,hashlib,importlib.util,io,json,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('publisher',HERE/'ovh_engine_publish.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
def meta(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(root,name,data):
    f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
def fails(fn,message):
    try:fn()
    except (RuntimeError,OSError,KeyError) as e:
        assert message in str(e),str(e)
    else:raise AssertionError('unexpected success: '+message)
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);p.LIVE=root/'live';p.HISTORY=root/'history';p.RUNTIME_PAYLOAD=root/'payload'
    for d in (p.LIVE,p.HISTORY,p.RUNTIME_PAYLOAD):d.mkdir()
    old_html=b'<script type="module" src="./swrlz-engine-v11.552.js"></script>'
    old={k:(old_html if k.endswith('.html') else ('old '+k).encode()) for k in p.RUNTIME_CORE}
    starter={k:('starter '+k).encode() for k in p.BOOTSTRAP_BASELINE}
    for k,b in {**old,**starter,'untouched.txt':b'preserve world files'}.items():write(p.LIVE,k,b)
    p.SEALED_SOURCE=meta(old_html)['sha256']
    prior_assets={k:meta(b) for k,b in {**old,**starter}.items()}
    (p.LIVE/p.SCOPED).write_text(json.dumps({'assets':prior_assets,'ovhRuntimeOverlay':{'assets':list(old)}}))
    core={**old,'swrlz-engine-v11.552.js':b'console.log("R09 test");'}
    controller={k:(HERE.parent/'projects/swrlz-forge-moba'/k).read_bytes() for k in p.RUNTIME_CONTROLLERS}
    assert {k:meta(v) for k,v in controller.items()}==p.RUNTIME_CONTROLLERS
    files={**core,**controller}
    for k,b in files.items():write(p.RUNTIME_PAYLOAD/'overlay',k,b)
    all_assets={k:meta(b) for k,b in files.items()}
    m={'schema':'swrlz-ovh-runtime-overlay-v1','target':str(p.LIVE),'sealedSourceSha256':p.SEALED_SOURCE,'requiredStarterAssets':{k:meta(b) for k,b in starter.items()},'assets':all_assets,'browserReceipt':{'realStarterCard':True,'errors':[],'hash':meta(starter[next(k for k in starter if k.startswith('scenes/'))])['sha256']},'qaOnly':False,'vrInventoryR09':{'deploymentApproved':True},'sourceCommit':'fixture-commit'}
    manifest=p.RUNTIME_PAYLOAD/'manifest.json'
    def stage(v):manifest.write_text(json.dumps(v))
    def unchanged():
        assert all((p.LIVE/k).read_bytes()==v for k,v in old.items())
        assert not any((p.LIVE/k).exists() for k in controller)
        assert (p.LIVE/'untouched.txt').read_bytes()==b'preserve world files'
    stage({**m,'assets':{**all_assets,'assets/models/unrelated.json':meta(b'bad')}});fails(p.deploy_runtime,'precisely the five');unchanged()
    stage({**m,'assets':{k:v for k,v in all_assets.items() if not k.startswith('assets/models/webxr-touch-v3/')}});fails(p.deploy_runtime,'R09 must include all eight');unchanged()
    stage({**m,'qaOnly':True});fails(p.deploy_runtime,'QA-only runtime');unchanged()
    stage({**m,'vrInventoryR09':{'deploymentApproved':False}});fails(p.deploy_runtime,'not explicitly sealed and authorized');unchanged()
    key=next(iter(controller));stage({**m,'assets':{**all_assets,key:meta(b'bad')}});fails(p.deploy_runtime,'Controller package digest');unchanged()
    stage(m);write(p.RUNTIME_PAYLOAD/'overlay',key,b'bad');fails(p.deploy_runtime,'Runtime payload mismatch');unchanged()
    write(p.RUNTIME_PAYLOAD/'overlay',key,controller[key])
    before=io.StringIO()
    with contextlib.redirect_stdout(before):p.runtime_gate_capabilities()
    assert 'SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1' in before.getvalue() and before.getvalue().count('SWRLZ_ENGINE_CONTROLLER_MISSING')==3
    out=io.StringIO()
    with contextlib.redirect_stdout(out):p.deploy_runtime()
    assert out.getvalue().count('SWRLZ_ENGINE_RUNTIME_ASSET_OK')==8
    assert all((p.LIVE/k).read_bytes()==v for k,v in files.items())
    assert (p.LIVE/'untouched.txt').read_bytes()==b'preserve world files'
    assert p.read_receipt(p.LIVE)['assets'][key]==all_assets[key]
    out=io.StringIO()
    with contextlib.redirect_stdout(out):p.deploy_runtime();p.runtime_gate_capabilities()
    assert out.getvalue().count('SWRLZ_ENGINE_RUNTIME_ASSET_OK')==8 and 'already-current' in out.getvalue() and out.getvalue().count('SWRLZ_ENGINE_CONTROLLER_MATCH')==3
    backup=p.HISTORY/(p.HISTORY/'previous').read_text().strip()
    originally=(backup/'index.html').read_bytes()
    (backup/'index.html').write_bytes(b'bad prior')
    fails(p.rollback,'Readback mismatch')
    assert (p.LIVE/'swrlz-engine-v11.552.js').read_bytes()==files['swrlz-engine-v11.552.js']
    (backup/'index.html').write_bytes(originally)
    p.rollback();unchanged()
    # Already-present exact controller files with no receipt may be adopted
    # only because the pinned bytes match; differing unknown files are refused.
    for k,b in controller.items():write(p.LIVE,k,b)
    write(p.LIVE,key,b'unknown');stage(m);fails(p.deploy_runtime,'Unknown runtime baseline')
    write(p.LIVE,key,controller[key]);p.deploy_runtime()
    assert all((p.LIVE/k).read_bytes()==b for k,b in files.items())
    p.rollback()
    assert all((p.LIVE/k).read_bytes()==b for k,b in {**old,**controller}.items())
print('PASS R09 exact eight bytes and MIT notice; five rollback; QA-only, incomplete, unknown, corrupt payload and corrupt rollback rejection; idempotent readback')
