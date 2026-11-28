#!/usr/bin/env python3
"""Stage OVH file menu repair and an isolated functional UI test."""
import hashlib,json,os
from pathlib import Path
R=Path('.deploy/engine-runtime/payload');U=Path('.deploy/engine-uv/payload')
rp=R/'manifest.json';up=U/'manifest.json'
r=json.loads(rp.read_text());u=json.loads(up.read_text())
assert r.get('qaOnly') is False and r['browserReceipt']['realStarterCard'] and not r['browserReceipt']['errors']
u['assets']={**u['assets'],**u.pop('unchangedAssets',{})}
assert u['assets']==r['requiredStarterAssets']
up.write_text(json.dumps(u,indent=2)+'\n')
rel='swrlz-engine-v11.552.js';p=R/'overlay'/rel;data=p.read_bytes()
def rec(d):return {'sha256':hashlib.sha256(d).hexdigest(),'bytes':len(d)}
assert rec(data)==r['assets'][rel]
marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
s=data.decode();assert s.count(marker)==1
feature=Path('scripts/ovh_model_file_menu_se578.js').read_text()
# Feature uses only existing DOM controls and native input handler.
clean=s.replace(marker,feature+'\n'+marker,1)
Path(os.environ['RUNNER_TEMP'],'se578-clean.mjs').write_text(clean)
raw=json.loads(Path('assets-source/engine-model-lab/prism-sentinel-r1.model.json').read_text())
qa=Path('scripts/ovh_model_file_menu_qa_se578.js').read_text().replace('__FILE_MENU_MODEL__',json.dumps(raw,separators=(',',':')))
p.write_text(clean.replace(marker,qa+'\n'+marker,1))
r['assets'][rel]=rec(p.read_bytes());r['qaOnly']=True
r['browserReceipt']={'realStarterCard':False,'errors':['Awaiting mobile and desktop file menu test']}
r['sourceCommit']=os.environ['GITHUB_SHA'];r['browserRun']=int(os.environ['GITHUB_RUN_ID'])
rp.write_text(json.dumps(r,indent=2)+'\n')
