#!/usr/bin/env python3
"""Render-only review bundle; never writes production payload or manifest."""
import argparse,json,hashlib
from pathlib import Path
from patch_studio_context_r01 import patch_runtime, patch_html
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
base=Path(__file__).resolve().parents[1]/'.deploy/engine-runtime/payload/overlay'
pins={
'index.html':'d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96',
'modeler.html':'d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96',
'swrlz-engine-v11.552.js':'7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482',
'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a',
'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2',
'assets/models/webxr-touch-v3/left.json':'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7',
'assets/models/webxr-touch-v3/right.json':'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8',
'assets/models/webxr-touch-v3/LICENSE.md':'463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
sha=lambda b:hashlib.sha256(b).hexdigest()
out=a.output.resolve();assert not out.is_relative_to(base.parent.parent) and not out.exists()
manifest={'schema':'studio-context-r01-review-v1','qaOnly':True,'deploymentApproved':False,'base':'901959472dd48d561062dac7f5117db59a7e7de8','assets':{}}
for rel,pin in pins.items():
    raw=(base/rel).read_bytes();assert sha(raw)==pin,rel
    new=patch_runtime(raw.decode()).encode() if rel.endswith('v11.552.js') else patch_html(raw.decode()).encode() if rel.endswith('.html') else raw
    dest=out/'overlay'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new)
    manifest['assets'][rel]={'sha256':sha(new),'bytes':len(new)}
assert manifest['assets']['index.html']==manifest['assets']['modeler.html']
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
