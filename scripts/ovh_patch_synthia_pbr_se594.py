#!/usr/bin/env python3
"""Build an opt-in native PBR viewport preview from the exact released SE593 asset.
The original scene and its editable material are never changed."""
import base64,hashlib,json,os,struct
from pathlib import Path
ROOT=Path('.deploy/engine-runtime/payload')
SCENE='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
SKIN='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
def sha(data):return hashlib.sha256(data).hexdigest()
def encode(data):return base64.b64encode(data).decode('ascii')
manifest_path=ROOT/'manifest.json';manifest=json.loads(manifest_path.read_text())
assert not manifest['qaOnly'] and manifest['browserReceipt']['realStarterCard'] and manifest['browserReceipt']['errors']==[]
runtime=ROOT/'overlay/swrlz-engine-v11.552.js'
assert sha(runtime.read_bytes())==manifest['assets']['swrlz-engine-v11.552.js']['sha256']=='af10be6ae6c17133d132641c6a810885d9b574e5ac5c937be0922f52c8a45467'
assert manifest['requiredStarterAssets'][SCENE]['sha256']=='6438b058b779a879ff67d254931f0d5f485c01b00ed5f777479914b44ab9fe7d'
assert manifest['requiredStarterAssets'][SKIN]['sha256']=='30a3f10e32a91e3cda68ecabc7d0f8edf90c632a8174d07c06d60f119ab30f96'
source=Path('.deploy/engine-uv/payload/overlay')/SCENE
data=source.read_bytes();assert sha(data)==manifest['requiredStarterAssets'][SCENE]['sha256']
part=json.loads(data)['project']['modelAtelier']['parts'][0];mesh=part['topologyMesh']
assert part['id']=='clean-topology-humanoid-base' and len(mesh['uvs'])==17760 and len(mesh['indices'])==45906
paint=part['uvPaintPNG'];assert sha(base64.b64decode(paint.split(',',1)[1]))==manifest['requiredStarterAssets'][SKIN]['sha256']
spec=dict(uv=encode(struct.pack('<%df'%len(mesh['uvs']),*mesh['uvs'])),indices=encode(struct.pack('<%dI'%len(mesh['indices']),*mesh['indices'])),paintHash=sha(paint.encode()))
maps={'packed':('metallic-roughness','25d8c2814155bf45d48cf6c3fa85eceb94dcb10774401ee5fc7909a2a9ffd9f0'),'normal':('normal','196917ee135e484010e2e2e895ebc21b8be4ad62b2c4771a090e293129f39e06'),'emissive':('emissive','43cca02b0edd429eb3a6dbe670e1be4ed13c9f43bc07fbc3f58e6430ecc9fef7')}
for key,(name,digest) in maps.items():
 b=(Path('pbr-source')/('SYNTHIA-SE593-'+name+'.png')).read_bytes()
 assert sha(b)==digest and b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(2048,2048)
 spec[key]='data:image/png;base64,'+encode(b)
s=runtime.read_text()
anchor='function atelierViewModeApply2(mesh,part){';assert s.count(anchor)==1
s=s.replace(anchor,'function se594NativeViewModeApply(mesh,part){',1)
anchor='function atelierViewRebuild(){';assert s.count(anchor)==1
display=Path('scripts/ovh_synthia_pbr_display_se594.js').read_text()
assert display.count('__SE594_SPEC__')==1
s=s.replace(anchor,display.replace('__SE594_SPEC__',json.dumps(spec,separators=(',',':')))+'\n'+anchor,1)
anchor='function atelierViewportControlsRefresh(){';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'se594RefreshButton();',1)
anchor='ModelAtelier.syncProject();initializeHistory("Opened Clean Topology Humanoid'
assert s.count(anchor)==1
s=s.replace(anchor,'ModelAtelier.syncProject();if(!await window.SWYRL_ENGINE_SYNTHIA_PBR.prepareStarter())throw Error("Synthia material startup unavailable");initializeHistory("Opened Clean Topology Humanoid',1)
# Do not reset the carefully fitted startup camera two frames after completion.
anchor='requestAnimationFrame(()=>requestAnimationFrame(()=>window.SWYRL_ENGINE_MODEL_ATELIER?.view?.("front")));toast("UV-first humanoid'
assert s.count(anchor)==1
s=s.replace(anchor,'toast("UV-first humanoid',1)
assert s.count('SE594_SYNTHIA_PBR_DISPLAY:')==1
out=Path('pbr-evidence');out.mkdir(exist_ok=True)
clean=s.encode()
(out/'clean-runtime.js').write_bytes(clean)
fixture=Path('scripts/ovh_synthia_pbr_display_fixture_se594.js').read_text()
anchor='function atelierViewRebuild(){';assert s.count(anchor)==1
s=s.replace(anchor,fixture+'\n'+anchor,1)
outer=Path('scripts/ovh_synthia_pbr_receipt_se594.js').read_text()
anchor='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';assert s.count(anchor)==1
s=s.replace(anchor,outer+'\n'+anchor,1)
runtime.write_text(s)
manifest['cleanPBRRuntime']=dict(sha256=sha(clean),bytes=len(clean))
manifest['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(runtime.read_bytes()),bytes=runtime.stat().st_size)
manifest['qaOnly']=True
manifest['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native PBR viewport inspection']}
manifest['sourceCommit']=os.environ['GITHUB_SHA'];manifest['browserRun']=int(os.environ['GITHUB_RUN_ID'])
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
(out/'build.json').write_text(json.dumps(dict(clean=manifest['cleanPBRRuntime'],candidate=manifest['assets']['swrlz-engine-v11.552.js'],scene=manifest['requiredStarterAssets'][SCENE],mapHashes={k:v[1] for k,v in maps.items()}),indent=2))
print('SE594_NATIVE_PBR_CANDIDATE',manifest['assets']['swrlz-engine-v11.552.js'])
