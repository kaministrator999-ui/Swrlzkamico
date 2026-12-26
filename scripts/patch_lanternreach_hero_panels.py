#!/usr/bin/env python3
"""Independent SE633 handheld character bubble panel composition."""
import argparse,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;MODULE='swrlz-engine-v11.552.js'
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Hero panel anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_runtime(s):
    assert 'function ef637RefreshHeroPanels(' not in s
    s=once(s,'function ef194RefreshHud(force=false){',(HERE/'lanternreach_hero_panels.js').read_text()+'\nfunction ef194RefreshHud(force=false){')
    s=once(s,' ef634RefreshHandheldHud(s,profile,named,portraitGame);',' ef634RefreshHandheldHud(s,profile,named,portraitGame);\n ef637RefreshHeroPanels(s,profile,named,portraitGame);')
    s=once(s,' if(!show){ef194.down.clear();ef194.resetStick?.();}',' if(!show){ef637ClearHeroPanels();ef194.down.clear();ef194.resetStick?.();}')
    s=once(s,"  if(!ef194.session||event.target?.closest?.('input,textarea,select,[contenteditable]'))return;","  if(!ef194.session||event.target?.closest?.('input,textarea,select,[contenteditable],#ef637HeroPanels'))return;")
    return s
def patch_html(s):
    assert 'id="ef637HeroPanelStyle"' not in s
    return once(s,'</head>','<style id="ef637HeroPanelStyle">\n'+(HERE/'lanternreach_hero_panels.css').read_text()+'</style>\n</head>')
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert a.source.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.source,a.output)
    j=a.output/MODULE;j.write_text(patch_runtime(j.read_text()))
    for name in ('index.html','modeler.html'):
        h=a.output/name;h.write_text(patch_html(h.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
if __name__=='__main__':main()
