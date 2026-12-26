#!/usr/bin/env python3
"""R04: stack the original gear slots above a 10×6 square inventory beside the live hero."""
import argparse,hashlib,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('R04 anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_js(s):
    equip='<section class="ef638-column ef638-equipment"><h3>Equipment <small>Unassigned slots</small></h3>\'+ef637EquipmentMarkup()+\'<p>Visible model gear is not connected to these slots.</p></section>'
    s=once(s,equip,'')
    s=once(s,'<section class="ef638-column ef638-backpack"><h3>Backpack','<section class="ef638-column ef638-storage" aria-label="Equipment and backpack"><div class="ef638-equipment"><h3>Equipment <small>Unassigned slots</small></h3>\'+ef637EquipmentMarkup()+\'</div><div class="ef638-backpack"><h3>Backpack')
    s=once(s,'Empty ten by four jigsaw layout preview','Empty ten by six jigsaw layout preview')
    s=once(s,"('<i></i>'.repeat(40))","('<i></i>'.repeat(60))")
    s=once(s,'Layout preview · item placement not connected yet.</p></section></div>','Layout preview · item placement not connected yet.</p></div></section></div>')
    return s
def patch_html(s):
    old='/* Long hand-slot labels stay fully readable at narrow landscape widths. */'
    assert old in s and '/* R04 stacked' not in s
    # Insert after final R03 style via unique anchor.
    anchor='font-size:8px;letter-spacing:-.15px;white-space:normal;overflow-wrap:normal;text-overflow:clip;overflow:visible;text-align:center;\n}'
    return once(s,anchor,anchor+'\n'+(HERE/'lanternreach_hero_inventory_r04.css').read_text())
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert not a.output.exists()
    shutil.copytree(a.source,a.output)
    j=a.output/'swrlz-engine-v11.552.js';j.write_text(patch_js(j.read_text()))
    for n in ('index.html','modeler.html'):
        h=a.output/n;h.write_text(patch_html(h.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
if __name__=='__main__':main()
