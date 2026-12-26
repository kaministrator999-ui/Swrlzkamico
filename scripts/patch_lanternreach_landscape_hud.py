#!/usr/bin/env python3
"""Independent standalone exploration portrait HUD patch; preserves the exact native camera/controls."""
from pathlib import Path
import argparse,shutil
ROOT=Path(__file__).resolve().parent
MODULE='swrlz-engine-v11.552.js'
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Handheld gameplay anchor changed: '+a[:100])
    return s.replace(a,b,1)
def patch_runtime(s):
    if 'function ef634HandheldPlayActive(' in s:raise ValueError('Handheld HUD already installed')
    s=once(s,'function ef194RefreshHud(force=false){',(ROOT/'lanternreach_landscape_hud.js').read_text()+'\nfunction ef194RefreshHud(force=false){')
    old=" if(heading){heading.id=named?'ef628HeroDisplay':'';const headingText=named?profile.name+' · Lanternreach':'SHATTERED VALE';if(heading.textContent!==headingText)heading.textContent=headingText;}"
    new=""" const portraitGame=ef634HandheldPlayActive(s);
 if(heading){heading.id=named?'ef628HeroDisplay':'';const headingText=portraitGame?(named?profile.name:currentProject?.arpg?.playableHero==='aeloria'?'Aeloria':'Nyx'):(named?profile.name+' · Lanternreach':'SHATTERED VALE');if(heading.textContent!==headingText)heading.textContent=headingText;}
 ef634RefreshHandheldHud(s,profile,named,portraitGame);"""
    s=once(s,old,new)
    s=once(s,"knob.style.transform='translate('+x*36+'px,'+y*36+'px)';e.preventDefault();e.stopPropagation();};\n pad.addEventListener('pointerdown'","const travel=hud.dataset.ef634Standalone==='true'?r.width*(36/112):36;knob.style.transform='translate('+x*travel+'px,'+y*travel+'px)';e.preventDefault();e.stopPropagation();};\n pad.addEventListener('pointerdown'")
    s=once(s,"document.body.classList.remove('ef628-game-session');window.dispatchEvent(new Event('resize'));","document.body.classList.remove('ef628-game-session');ef634ClearHandheldHud();window.dispatchEvent(new Event('resize'));")
    s=once(s,"document.body.classList.add('ef628-game-session');window.dispatchEvent(new Event('resize'));","document.body.classList.add('ef628-game-session');window.dispatchEvent(new Event('resize'));ef194RefreshHud(true);")
    return s
def patch_html(s):
    if 'id="ef634PortraitPlayStyle"' in s:raise ValueError('Handheld HUD style already installed')
    return once(s,'</head>','<style id="ef634PortraitPlayStyle">\n'+(ROOT/'lanternreach_landscape_hud.css').read_text()+'</style>\n</head>')
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();assert a.source.resolve()!=a.output.resolve() and not a.output.exists()
    shutil.copytree(a.source,a.output)
    js=a.output/MODULE;js.write_text(patch_runtime(js.read_text()))
    for k in ('index.html','modeler.html'):
        f=a.output/k;f.write_text(patch_html(f.read_text()))
    assert (a.output/'index.html').read_bytes()==(a.output/'modeler.html').read_bytes()
if __name__=='__main__':main()
