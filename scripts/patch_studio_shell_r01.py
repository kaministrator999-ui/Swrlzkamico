#!/usr/bin/env python3
"""Source-only Studio Shell R01. Apply to a separate compatible overlay, never production."""
import argparse, hashlib, json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
MODULE = "swrlz-engine-v11.552.js"
MARK = "SE-STUDIO-SHELL-R01"
def one(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"Expected a single studio anchor: {old[:90]!r}, found {s.count(old)}")
    return s.replace(old, new, 1)

def patch_js(s):
    if MARK in s: raise ValueError("Studio shell already applied")
    # Only the existing engine §wyvel adapter is changed; the original Orbit
    # controls, selection handler, authority checks and drag geometry remain.
    start = s.index("function installWheely(adapter) {")
    end = s.index("/* SE567: global launcher", start)
    wheel = s[start:end]
    wheel = one(wheel, '  const reduce=()=>matchMedia', (HERE/"studio_shell_r01_directory.js").read_text()+"\n  const reduce=()=>matchMedia")
    wheel = one(wheel, '    const query=clean(searchInput.value).toLowerCase(), active=adapter.active();', '    const query=clean(searchInput.value).toLowerCase(), active=adapter.active();')
    wheel = one(wheel, '    if(!visible||!geometry)return;const g=geometry, n=list.length;', '    if(!visible||!geometry||studioDirectory&&studioView==="directory")return;const g=geometry, n=list.length;')
    wheel = one(wheel, 'if(!reduce()&&now-lastDragon>33)', 'if((!studioDirectory||studioView==="orbit")&&!reduce()&&now-lastDragon>33)')
    wheel = one(wheel, '    searchBox.hidden=true;searchInput.value="";setUtilityMode("navigation");phase=0;velocity=0;lastTime=0;layout();refresh(true);',
      '    searchBox.hidden=true;searchInput.value="";setUtilityMode("navigation");phase=0;velocity=0;lastTime=0;\n    if(studioDirectory){studioSearch.value="";chooseStudioView(readStudioView(),false,false)}\n    layout();refresh(true);')
    wheel = one(wheel, 'closeBtn.focus({preventScroll:true})}});', '(studioDirectory&&studioView==="directory"?directoryClose:closeBtn).focus({preventScroll:true})}});')
    wheel = one(wheel, 'e.target!==searchInput&&["ArrowLeft","ArrowUp","ArrowRight","ArrowDown"].includes(e.key)', '(!studioDirectory||studioView==="orbit")&&e.target!==searchInput&&["ArrowLeft","ArrowUp","ArrowRight","ArrowDown"].includes(e.key)')
    wheel = one(wheel, '.filter(el=>el.getClientRects().length&&!el.hidden);', '.filter(el=>el.getClientRects().length&&!el.hidden&&!el.closest("[inert]")&&!el.disabled);')
    wheel = one(wheel, '  window.addEventListener("resize",()=>{if(visible){layout();paint()}});', '  window.addEventListener("resize",()=>{if(visible&&(!studioDirectory||studioView==="orbit")){layout();paint()}});')
    return s[:start]+wheel+s[end:]

def patch_html(s):
    if MARK in s: raise ValueError("Studio shell already applied")
    css = (HERE/"studio_shell_r01.css").read_text()
    return one(s, "</head>", '<style id="seStudioShellR01">\n'+css+'\n</style>\n</head>')

def build(source, output):
    if output.exists(): raise ValueError("Output already exists; choose an isolated directory")
    assert (source/MODULE).is_file()
    shutil.copytree(source, output)
    (output/MODULE).write_text(patch_js((source/MODULE).read_text()))
    for name in ("index.html","modeler.html"):
        (output/name).write_text(patch_html((source/name).read_text()))
    assert (output/"index.html").read_bytes() == (output/"modeler.html").read_bytes()
    print(json.dumps({name:hashlib.sha256((output/name).read_bytes()).hexdigest() for name in (MODULE,"index.html","modeler.html")}, indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True,help="Existing overlay directory")
    p.add_argument("--output",type=Path,required=True,help="New private output overlay directory")
    a=p.parse_args()
    build(a.source.resolve(),a.output.resolve())
