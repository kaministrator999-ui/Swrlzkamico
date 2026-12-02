#!/usr/bin/env python3
"""Build isolated Vesper starter candidate using native SE runtime; no server or production writes."""
import hashlib,json,shutil
from pathlib import Path

ROOT=Path('.deploy/engine-runtime/payload')
UV=Path('.deploy/engine-uv/payload')
OUT=Path('vesper-candidate')
SRC=Path('assets-source/vesper-moonveil/r3')
SCENE='scenes/model-atelier-vesper-moonveil.swyrl.json'
RUNTIME='swrlz-engine-v11.552.js'
EXPECTED='dc78aa88a874ed075ab450ca68f87df1f3d4a16a5dc5cc71b77b02b97ef48b3f'
def sha(data):return hashlib.sha256(data).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,('anchor mismatch',a,s.count(a))
    return s.replace(a,b,1)
def main():
    chunks=sorted(SRC.glob('part-*.chunk'))
    assert [p.name for p in chunks]==[f'part-{i:02}.chunk' for i in range(27)]
    data=b''.join(p.read_bytes() for p in chunks)
    assert len(data)==13348884 and sha(data)==EXPECTED,'Vesper source integrity mismatch'
    j=json.loads(data);m=j['project']['modelAtelier'];parts=m['parts']
    assert j['project']['canonicalId']=='model-atelier-vesper-moonveil'
    assert len(parts)==143 and len({p['id'] for p in parts})==143
    assert sum(len(p['topologyMesh']['positions'])//3 for p in parts)==173896
    assert sum(len(p['topologyMesh']['indices'])//3 for p in parts)==347240
    manifest=json.loads((ROOT/'manifest.json').read_text())
    assert manifest['qaOnly'] is False
    for rel,rec in manifest['assets'].items():
        raw=(ROOT/'overlay'/rel).read_bytes()
        assert len(raw)==rec['bytes'] and sha(raw)==rec['sha256'],rel
    shutil.copytree(ROOT/'overlay',OUT,dirs_exist_ok=True)
    shutil.copytree(UV/'overlay',OUT,dirs_exist_ok=True)
    p=OUT/SCENE;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    js=(OUT/RUNTIME).read_text()
    anchor='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
    js=once(js,anchor,Path('scripts/ovh_vesper_native_starter.js').read_text()+'\n'+anchor)
    (OUT/RUNTIME).write_text(js)
    card='<button class="project-card den" data-project-template="model-atelier-vesper-moonveil"><span class="project-icon">&#9789;</span><strong>Vesper · Moonveil Familiar</strong><span class="template-tag">STARTER MODEL · CHARACTER SCULPT · R3</span><p>Original stylized astral mage creature. Editable master geometry candidate; visual review pending.</p><span class="hint den-glow">Open in Model Studio</span></button>'
    point='<button class="project-card den" data-project-template="sorting-hat">'
    for rel in ('index.html','modeler.html'):
        p=OUT/rel;s=p.read_text();p.write_text(once(s,point,card+point))
    receipt={'scene':SCENE,'sha256':sha(data),'bytes':len(data),'parts':len(parts),'vertices':173896,'triangles':347240,'runtime':sha((OUT/RUNTIME).read_bytes()),'productionChanged':False,'visualApproval':False}
    (OUT/'vesper-source-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':main()
