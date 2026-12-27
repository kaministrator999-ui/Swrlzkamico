#!/usr/bin/env python3
"""Portrait lab dock experiment; exact R03 source required."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODULE="swrlz-engine-v11.552.js"
def build(source,output):
    assert "SE-STUDIO-WORKFLOW-R03" in (source/MODULE).read_text()
    if output.exists():raise ValueError("Output exists")
    shutil.copytree(source,output)
    css=(HERE/"studio_workflow_r04.css").read_text()
    for name in ("index.html","modeler.html"):
        s=(source/name).read_text()
        assert "SE-STUDIO-WORKFLOW-R04" not in s and s.count("</head>")==1
        (output/name).write_text(s.replace("</head>",'<style id="seStudioWorkflowR04">\n'+css+'\n</style>\n</head>',1))
    print(json.dumps({n:hashlib.sha256((output/n).read_bytes()).hexdigest() for n in (MODULE,"index.html","modeler.html")},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();build(a.source.resolve(),a.output.resolve())
