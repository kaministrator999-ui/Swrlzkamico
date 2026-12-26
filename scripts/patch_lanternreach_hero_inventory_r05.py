#!/usr/bin/env python3
"""R05: gear embedded along the hero viewport edges, backpack stays 10×6."""
import argparse,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Inventory R05 anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_js(s):
    equip='<div class="ef638-equipment"><h3>Equipment <small>Unassigned slots</small></h3>\'+ef637EquipmentMarkup()+\'</div>'
    s=once(s,equip,'')
    s=once(s,'<p id="ef638PreviewError" hidden>Live character preview unavailable.</p></div>','<p id="ef638PreviewError" hidden>Live character preview unavailable.</p>'+equip+'</div>')
    return once(s,'aria-label="Equipment and backpack"','aria-label="Backpack"')
def patch_html(s):
    prior='/* R04 stacked gear and 60-square storage, next to the native character. */'
    assert prior in s and '/* R05 viewport equipment' not in s
    anchor=' #ef638InventoryScreen .ef638-storage .ef638-grid{width:min(100%,275px)}\n}'
    return once(s,anchor,anchor+'\n'+(HERE/'lanternreach_hero_inventory_r05.css').read_text())
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert not a.output.exists()
    shutil.copytree(a.source,a.output)
    j=a.output/'swrlz-engine-v11.552.js';j.write_text(patch_js(j.read_text()))
    for n in ('index.html','modeler.html'):
        h=a.output/n;h.write_text(patch_html(h.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
if __name__=='__main__':main()
