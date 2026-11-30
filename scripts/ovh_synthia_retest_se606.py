#!/usr/bin/env python3
"""SE606B: retest immutable approved model/runtime with bounded QA framebuffer."""
import hashlib,json,os
from pathlib import Path
T=Path('.deploy/engine-runtime/payload');R=Path('.deploy/engine-uv/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
def sha(b):return hashlib.sha256(b).hexdigest()
p=T/'manifest.json';m=json.loads(p.read_text());u=R/'manifest.json';v=json.loads(u.read_text())
assert m['qaOnly'] and m['browserRun']==46353557257 and v['browserRun']==46353557257
assert m['assets']['swrlz-engine-v11.552.js']['sha256']=='69db6278d42e78f5b39248115f2032c27fb4c3871f89d8060d86a73688beb01a'
assert m['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
assert v['assets']==m['requiredStarterAssets']
for rel,rec in v['assets'].items():
 b=(R/'overlay'/rel).read_bytes();assert sha(b)==rec['sha256'] and len(b)==rec['bytes']
assert sha((R/'overlay'/S).read_bytes())=='7ab6e4cc63cc54c284ea6df1e59ee6f60ee1a65103be5bd8f53836496f885e74'
src=Path('repair-source');clean=(src/'clean-runtime.js').read_bytes()
assert sha(clean)=='dfa53e70aca18e72d34e8f284de68736b381d50c75e3ac6dddee7c3ec271ba80'
assert (src/'SYNTHIA-SE606.swyrl.json').read_bytes()==(R/'overlay'/S).read_bytes()
s=clean.decode();inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
assert s.count(inner)==s.count(marker)==1
s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se606.js').read_text()+'\n'+inner,1)
s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se606.js').read_text()+'\n'+marker,1)
path=T/'overlay/swrlz-engine-v11.552.js';path.write_text(s)
m['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size)
m['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting bounded framebuffer native pose QA']};m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID']);p.write_text(json.dumps(m,indent=2)+'\n')
v['browserRun']=int(os.environ['GITHUB_RUN_ID']);v['candidateCommit']=os.environ['GITHUB_SHA'];u.write_text(json.dumps(v,indent=2)+'\n')
out=Path('geometry-evidence');out.mkdir(exist_ok=True)
for name in ('clean-runtime.js','SYNTHIA-SE606.swyrl.json','uv-audit.json','animation-build.json'):(out/name).write_bytes((src/name).read_bytes())
report=json.loads((out/'animation-build.json').read_text());report['fixture']=m['assets']['swrlz-engine-v11.552.js'];(out/'animation-build.json').write_text(json.dumps(report,indent=2))
print('SE606_EXACT_RETRY',report)
