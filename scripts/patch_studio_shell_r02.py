#!/usr/bin/env python3
"""Source-only Studio Shell R02 refinements; consumes Studio Shell R01 overlay."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
MODULE="swrlz-engine-v11.552.js"
def one(s,o,n):
    if s.count(o)!=1:raise ValueError(f"Expected one R02 anchor: {o[:100]!r}; found {s.count(o)}")
    return s.replace(o,n,1)
def patch_js(s):
    assert "SE-STUDIO-SHELL-R01" in s and "SE-STUDIO-SHELL-R02" not in s
    i=s.index("/* SE567: global launcher")
    v=s[i:]
    v=one(v,'pose:[["Pose controls"', 'pose:[["Open Rigging","#se496GoRig","⌬"],["Pose controls"')
    v=one(v,'animate:[["Lab controls"', 'animate:[["Open Rigging","#se496GoRig","⌬"],["Lab controls"')
    v=one(v,'    const available=b=>!!(b&&!b.disabled&&b.getAttribute("aria-disabled")!=="true"&&!b.closest("[inert]"));',
      (HERE/"studio_shell_r02_actions.js").read_text())
    v=one(v,'      list.forEach(([name,selector,icon],i)=>{', '      const visibleActions=list.filter(([,selector])=>selector!=="#se496GoRig"||needsArmature());\n      visibleActions.forEach(([name,selector,icon],i)=>{')
    v=one(v,'if(!available(target))return;closeContext();target.click()', 'if(!available(target,selector))return;closeContext();target.click()')
    v=one(v,'b.title=name;b.disabled=!available(q(selector));', 'b.disabled=!available(q(selector),selector);const blocked=toolBlockedReason(selector);b.title=name+(b.disabled&&blocked?" — "+blocked:"");')
    v=one(v,'make("span","se566-context-label",b).textContent=name;', 'make("span","se566-context-label",b).textContent=name;if(b.disabled&&blocked){make("small","se-studio-tool-reason",b).textContent=blocked;b.setAttribute("aria-description",blocked)}')
    v=one(v,'const a=i*2*Math.PI/list.length-Math.PI/2;', 'const a=i*2*Math.PI/visibleActions.length-Math.PI/2;')
    v=one(v,'      if(contextMode!==null&&contextMode!==mode)closeContext();', '      if(contextMode!==null&&contextMode!==mode)closeContext();\n      markEmptyTopbar(mode,gated);')
    return s[:i]+v
def patch_html(s):
    assert "SE-STUDIO-SHELL-R01" in s and "SE-STUDIO-SHELL-R02" not in s
    # Earlier generated style boundaries contained literal backslash-n tokens.
    # Replace only these exact known boundary sequences, preserving CSS and scripts.
    for name in ("se479RimVisibleSideStyles","se509RailReexpand"):
        s=one(s,'\\n</style>\\n<style id="'+name+'">','\n</style>\n<style id="'+name+'">')
    css=(HERE/"studio_shell_r02.css").read_text()
    return one(s,"</head>",'<style id="seStudioShellR02">\n'+css+'\n</style>\n</head>')
def build(source,output):
    if output.exists():raise ValueError("Output exists")
    shutil.copytree(source,output)
    (output/MODULE).write_text(patch_js((source/MODULE).read_text()))
    for name in ("index.html","modeler.html"):(output/name).write_text(patch_html((source/name).read_text()))
    assert (output/"index.html").read_bytes()==(output/"modeler.html").read_bytes()
    print(json.dumps({n:hashlib.sha256((output/n).read_bytes()).hexdigest() for n in (MODULE,"index.html","modeler.html")},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();build(a.source.resolve(),a.output.resolve())
