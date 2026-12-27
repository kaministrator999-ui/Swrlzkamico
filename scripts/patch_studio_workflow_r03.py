#!/usr/bin/env python3
"""R03: native file-import parity across Model Studio and Drive."""
import argparse,hashlib,json,shutil
from pathlib import Path
MODULE="swrlz-engine-v11.552.js"
def one(s,o,n):
    if s.count(o)!=1:raise ValueError(f"Expected exactly one R03 anchor: {o!r}; got {s.count(o)}")
    return s.replace(o,n,1)
def patch_js(s):
    assert "SE-STUDIO-SHELL-R02" in s and "SE-STUDIO-WORKFLOW-R03" not in s
    # Accept direct native native documents as well as the existing wrapped export.
    # All subsequent mesh, transform, reference, assembly, pose and rig validation remains mandatory.
    s=one(s,'raw?.schema==="swyrl-model-atelier-v1"?raw.model:raw?.project?.modelAtelier',
      'raw?.schema==="swyrl-model-atelier-v1"?(raw.model??raw):raw?.project?.modelAtelier/* SE-STUDIO-WORKFLOW-R03 */')
    # Reuse the native Frame All routine after successful import. This is a view-only
    # convenience, not part of validation/commit; viewport failure must not report a rejected model.
    s=one(s,'atelierRefPaint();status2("Validated model, poses, attachments and portable reference images imported. Undo restores all model data.")',
      'atelierRefPaint();try{se430ModelCamera2.frame("all",true)}catch{}status2("Validated model, poses, attachments and portable reference images imported. Undo restores all model data.")')
    # The hidden Rigging select was treated as authoritative after Pose Lab
    # changed se220Joint. Refresh reflects actual selection, never stale DOM state.
    s=one(s,'if(joint){const chosen=joint.value;joint.replaceChildren(...rig.bones.map',
      'if(joint){const chosen=se220Joint;joint.replaceChildren(...rig.bones.map')
    return s
def build(source,output):
    if output.exists():raise ValueError("Output exists")
    shutil.copytree(source,output)
    (output/MODULE).write_text(patch_js((source/MODULE).read_text()))
    print(json.dumps({n:hashlib.sha256((output/n).read_bytes()).hexdigest() for n in (MODULE,"index.html","modeler.html")},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();build(a.source.resolve(),a.output.resolve())
