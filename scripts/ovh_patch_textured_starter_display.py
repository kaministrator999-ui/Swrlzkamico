#!/usr/bin/env python3
"""Narrow, auditable runtime delivery patch: show textured starter on open."""
import hashlib,json,os
from pathlib import Path
rt=Path('.deploy/engine-runtime/payload');mfile=rt/'manifest.json';m=json.loads(mfile.read_text())
assert not m['qaOnly'] and m['browserReceipt']['realStarterCard'] and m['browserReceipt']['errors']==[]
assert m['texturePngSha256']=='e7a8ad70d424eab06c74d3eede8a5f99d5159fd8e802475ffdf0f0c7dbd6776a'
assert set(m['textureVerification'])=={'desktop','mobile'}
p=rt/'overlay/swrlz-engine-v11.552.js';data=p.read_bytes()
assert hashlib.sha256(data).hexdigest()==m['assets']['swrlz-engine-v11.552.js']['sha256']=='873016892c60b32e353d8a12237a254bd8fa765ef9151a5308a09071037e7f41'
s=data.decode()
anchor='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
assert s.count(anchor)==1
s=s.replace(anchor,Path('scripts/ovh_humanoid_starter_material_view.js').read_text()+'\n'+anchor,1)
anchor='window.SWYRL_ENGINE_CLEAN_TOPOLOGY=Object.freeze('
assert s.count(anchor)==1
start=s.index(anchor);end=s.index('});',start)+3
assert end-start<1000 and 'status:' in s[start:end]
s=s[:end]+'\n'+Path('scripts/ovh_humanoid_starter_open.js').read_text()+'\n'+s[end:]
p.write_text(s)
m['assets']['swrlz-engine-v11.552.js']={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native textured startup verification']}
m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=os.environ['GITHUB_RUN_ID']
mfile.write_text(json.dumps(m,indent=2)+'\n')
print('SWRLZ_NATIVE_STARTER_DISPLAY_PATCH_READY',m['assets']['swrlz-engine-v11.552.js'])
