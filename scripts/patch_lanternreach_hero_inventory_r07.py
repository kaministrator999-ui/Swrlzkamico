#!/usr/bin/env python3
"""R07 recovered: flat inventory refinements, based only on the exact R05 review."""
import argparse, hashlib, shutil
from pathlib import Path
BASE_JS='539cfac04a52dd4e7c10519054effbe90c6316b5bb95524d818eb7835e4374ec'
BASE_HTML='c1155c5f847b5339797fd979c620298d162f9430148f56a7f4e014a8a12ed759'
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('R07 anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_js(s):
    s=once(s,'error:null,drag:null};\nfunction ef638InventoryActive','error:null,drag:null,stats:false};\nfunction ef638InventoryActive')
    s=once(s,'<button type="button" id="ef638Close" aria-label="Close inventory">× <span>Close</span></button>','<button type="button" id="ef638StatsToggle" aria-label="Show character stats" aria-pressed="false" title="Show character stats"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 19h14M7 16v-4M12 16V7M17 16V4"/><path d="M4 4h4v4H4z"/></svg></button><button type="button" id="ef638Close" aria-label="Close inventory" title="Close inventory">×</button>')
    s=once(s,'<span class="ef638-preview-badge">CURRENT CHARACTER</span>','<span class="ef638-preview-badge">CURRENT CHARACTER</span><section id="ef638StatsSheet" aria-label="Character stats" hidden><h3>Character stats</h3><dl><dt>Character</dt><dd data-ef638="name"></dd><dt>Class</dt><dd data-ef638="class"></dd><dt>Mode</dt><dd>Exploration</dd><dt>Level</dt><dd data-ef638="level"></dd><dt>Health</dt><dd data-ef638="health"></dd><dt>Mana</dt><dd data-ef638="mana"></dd></dl><p>Class attributes and skill progression are not configured yet.</p></section>')
    s=once(s,'<div class="ef638-rotate"><button type="button" data-rotate="-1" aria-label="Rotate character left">↶</button><button type="button" data-rotate="0" aria-label="Reset front view">Front</button><button type="button" data-rotate="1" aria-label="Rotate character right">↷</button><small>Drag to rotate</small></div>','<div class="ef638-rotate"><small>Drag to rotate · Home resets view</small></div>')
    s=once(s,'function ef638EnsureInventory(){', '''function ef638SetStats(open){
 const v=ef638Inventory,r=v.root;if(!r)return false;v.stats=!!open;v.drag=null;r.dataset.view=v.stats?'stats':'hero';
 const sheet=r.querySelector('#ef638StatsSheet'),toggle=r.querySelector('#ef638StatsToggle');sheet.hidden=!v.stats;
 const label=v.stats?'Show character view':'Show character stats';toggle.setAttribute('aria-pressed',String(v.stats));toggle.setAttribute('aria-label',label);toggle.title=label;
 r.querySelector('#ef638HeroViewport').setAttribute('aria-label',v.stats?'Character stats':'Rotatable 3D character. Drag horizontally or use left and right arrows.');return v.stats;
}
function ef638EnsureInventory(){''')
    s=once(s," r.querySelector('#ef638Close').onclick=()=>ef638CloseInventory();"," r.querySelector('#ef638Close').onclick=()=>ef638CloseInventory();\n r.querySelector('#ef638StatsToggle').onclick=()=>{if(ef638InventoryActive())ef638SetStats(!ef638Inventory.stats);};")
    s=once(s," for(const b of r.querySelectorAll('[data-rotate]'))b.onclick=()=>rotate(Number(b.dataset.rotate));\n",'')
    s=once(s,"if(!ef638InventoryActive())return;ef638Inventory.drag=","if(!ef638InventoryActive()||ef638Inventory.stats)return;ef638Inventory.drag=")
    s=once(s,"if(['ArrowLeft','ArrowRight','Home'].includes(e.key))","if(!ef638Inventory.stats&&['ArrowLeft','ArrowRight','Home'].includes(e.key))")
    s=once(s,"const n=r.querySelector('[data-ef638=\"'+k+'\"]');if(n&&n.textContent!==v)n.textContent=v","for(const n of r.querySelectorAll('[data-ef638=\"'+k+'\"]'))if(n.textContent!==v)n.textContent=v")
    s=once(s,"set('class',hero==='aeloria'?'Emberdrake':'Void Duelist');const count=","set('class',hero==='aeloria'?'Emberdrake':'Void Duelist');const num=v=>Number.isFinite(v)?String(Math.round(v)):'—';set('level',num(s.level));set('health',num(s.hp)+' / '+num(s.maxHp));set('mana',num(s.mana)+' / '+num(s.maxMana));const count=")
    s=once(s,"r.hidden=false;r.dataset.previewError='false';","r.hidden=false;ef638SetStats(false);r.dataset.previewError='false';")
    s=once(s,"if(v.root)v.root.hidden=true;v.session=null;","if(v.root){ef638SetStats(false);v.root.hidden=true;}v.session=null;")
    s=once(s,"if(!ef638InventoryActive())return false;const v=ef638Inventory,r=v.root,hero=v.hero,sceneArg=v.scene,cam=v.camera;","if(!ef638InventoryActive())return false;const v=ef638Inventory,r=v.root,hero=v.hero,sceneArg=v.scene,cam=v.camera;if(v.stats)return true;")
    s=once(s,"active:ef638InventoryActive(),angle:ef638Inventory.angle,","active:ef638InventoryActive(),view:ef638Inventory.stats?'stats':'hero',angle:ef638Inventory.angle,")
    # Slots remain unassigned without a real equipment state, never infer gear from the visible mesh.
    s=once(s,'class="ef638-equip-slot" data-slot="','class="ef638-equip-slot" data-empty="true" data-slot="')
    return s
CSS='''
/* R07: no visible rotation buttons, icon-only close and view switch, empty slot ghosts. */
#ef638InventoryScreen #ef638Close{min-width:44px;width:44px;font-size:27px;line-height:1;padding:0}
#ef638InventoryScreen #ef638StatsToggle{min-width:44px;width:44px;height:44px;display:grid;place-items:center;padding:0;color:#d4bb8b;border:1px solid #725e40;background:#192630;border-radius:8px}
#ef638InventoryScreen #ef638StatsToggle[aria-pressed=true]{background:#624a38;color:#ffe3af;border-color:#e3bf78}
#ef638InventoryScreen #ef638StatsToggle svg{width:21px;height:21px}
#ef638InventoryScreen .ef638-character .ef638-equip-slot[data-empty=true]{background:linear-gradient(145deg,#1f2b34ee,#101820e0);border-color:#7e6c4b88;color:#b8b09c}
#ef638InventoryScreen .ef638-equip-slot[data-empty=true] svg{opacity:.38}
#ef638InventoryScreen .ef638-equip-slot[data-empty=true] span{opacity:.74}
#ef638InventoryScreen .ef638-rotate{min-height:15px;justify-content:center;padding:1px 4px}
#ef638InventoryScreen .ef638-rotate small{color:#b6b9bf;font-size:10px}
#ef638InventoryScreen #ef638StatsSheet{position:absolute;z-index:2;inset:22px clamp(65px,9vw,93px) 20px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;overflow:auto;padding:8px 12px;background:linear-gradient(155deg,#243340,#111923);border:1px solid #92794f95;border-radius:8px;color:#e5dece;pointer-events:auto}
#ef638InventoryScreen #ef638StatsSheet[hidden]{display:none!important}
#ef638InventoryScreen #ef638StatsSheet h3{font:650 15px/1.1 system-ui;color:#e9c998;margin:0 0 9px}
#ef638InventoryScreen #ef638StatsSheet dl{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:7px 8px;margin:0;font:500 11px/1.2 system-ui}
#ef638InventoryScreen #ef638StatsSheet dt{color:#aab8c4}
#ef638InventoryScreen #ef638StatsSheet dd{margin:0;text-align:right;overflow-wrap:anywhere;color:#fff0d5}
#ef638InventoryScreen #ef638StatsSheet p{font:400 10px/1.3 system-ui;color:#aab8c4;margin:9px 0 0}
#ef638InventoryScreen[data-view=stats] .ef638-rotate small{visibility:hidden}
#ef638InventoryScreen[data-view=stats] .ef638-preview-badge{visibility:hidden}
#ef638InventoryScreen[data-view=stats] #ef638HeroViewport{background:#111923!important}
@media(max-width:500px){#ef638InventoryScreen #ef638StatsSheet{inset:22px 63px 20px;padding:7px 8px}#ef638InventoryScreen #ef638StatsSheet dl{font-size:10px;gap:5px}}
'''
def patch_html(s):
    a='/* R05 viewport equipment: slim original silhouettes flank the live hero. */';i=s.index(a);j=s.index('</style>',i)
    return s[:j]+CSS+s[j:]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert not a.output.exists()
    assert sha(a.source/'swrlz-engine-v11.552.js')==BASE_JS
    assert sha(a.source/'index.html')==sha(a.source/'modeler.html')==BASE_HTML
    shutil.copytree(a.source,a.output)
    j=a.output/'swrlz-engine-v11.552.js';j.write_text(patch_js(j.read_text()))
    for n in ('index.html','modeler.html'):
        h=a.output/n;h.write_text(patch_html(h.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
    print('R07 local candidate',sha(j),sha(a.output/'index.html'))
if __name__=='__main__':main()
