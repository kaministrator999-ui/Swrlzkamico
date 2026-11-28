#!/usr/bin/env python3
"""Prepare an isolated candidate only; never publish QA-instrumented engine."""
import hashlib,json
from pathlib import Path
R=Path('.deploy/engine-runtime/payload')
U=Path('.deploy/engine-uv/payload')
rp=R/'manifest.json';up=U/'manifest.json'
r=json.loads(rp.read_text());u=json.loads(up.read_text())
assert r.get('qaOnly') is False
assert r['browserReceipt']['realStarterCard'] and not r['browserReceipt']['errors']
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==r['requiredStarterAssets']
for path, rec in u['assets'].items():
    data=(U/'overlay'/path).read_bytes()
    assert len(data)==rec['bytes'] and hashlib.sha256(data).hexdigest()==rec['sha256']
up.write_text(json.dumps(u,indent=2)+'\n')
rel='swrlz-engine-v11.552.js'
p=R/'overlay'/rel;data=p.read_bytes()
assert hashlib.sha256(data).hexdigest()==r['assets'][rel]['sha256']
marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
s=data.decode();assert s.count(marker)==1
files=[json.loads(Path('assets-source/engine-model-lab/prism-sentinel-r%d.model.json'%i).read_text()) for i in (1,2)]
fixture=Path('scripts/ovh_model_lab_roundtrip.js').read_text()
assert fixture.count('__ASSET_LAB_FILES__')==1
fixture=fixture.replace('__ASSET_LAB_FILES__',json.dumps(files,separators=(',',':')))
p.write_text(s.replace(marker,fixture+'\n'+marker,1))
r['assets'][rel]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
r['qaOnly']=True;r['browserReceipt']={'realStarterCard':False,'errors':['Awaiting asset lab native import/export test']}
rp.write_text(json.dumps(r,indent=2)+'\n')
