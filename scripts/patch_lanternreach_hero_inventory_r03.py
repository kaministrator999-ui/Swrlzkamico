#!/usr/bin/env python3
"""Review-only R03 full-screen character inventory on the exact R02 module.
No asset refs, menu preview, authored geometry, save schema or deployment changes.
"""
import argparse,hashlib,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;MODULE='swrlz-engine-v11.552.js'
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Inventory R03 anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_runtime(s):
    assert 'function ef638RenderInventory(' not in s
    old=(HERE/'lanternreach_hero_panels.js').read_text();new=(HERE/'lanternreach_hero_panels_r03.js').read_text()
    assert hashlib.sha256(old.encode()).hexdigest()=='c7655daaabdb6b617fd7817a1182b4690b83d8d48e787e1cdd9538cf55e8f0f4'
    s=once(s,old,new)
    s=once(s,'function ef194Update(dt){\n const s=ef194.session;if(!s||paused)return;','function ef194Update(dt){\n const s=ef194.session;if(!s||paused||ef638InventoryActive())return;')
    s=once(s,"  if(!ef194.session||event.target?.closest?.('input,textarea,select,[contenteditable],#ef637HeroPanels'))return;","  if(!ef194.session||ef638InventoryActive()||event.target?.closest?.('input,textarea,select,[contenteditable],#ef637HeroPanels,#ef638InventoryScreen'))return;")
    s=once(s,'else if(!document.getElementById("ef628GameMenu")?.open&&shouldRenderFrame(frameNow)){renderer.render(scene,camera);se189Rendered=true}','else if(!document.getElementById("ef628GameMenu")?.open&&shouldRenderFrame(frameNow)){if(!ef638RenderInventory())renderer.render(scene,camera);se189Rendered=true}')
    return s
def patch_html(s):
    old=(HERE/'lanternreach_hero_panels.css').read_text();new=(HERE/'lanternreach_hero_panels_r03.css').read_text()
    assert hashlib.sha256(old.encode()).hexdigest()=='59915fceedfb104fe17f648cac1babe69f04303de94166743e103477312dc74c'
    return once(s,old,new)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert a.source.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.source,a.output)
    j=a.output/MODULE;j.write_text(patch_runtime(j.read_text()))
    for name in ('index.html','modeler.html'):
        h=a.output/name;h.write_text(patch_html(h.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
if __name__=='__main__':main()
