#!/usr/bin/env python3
"""Full-screen actual 3D Character Select, transparent left control rail."""
import sys,shutil
from pathlib import Path
SRC,OUT=map(Path,sys.argv[1:3]);assert SRC.resolve()!=OUT.resolve() and not OUT.exists();shutil.copytree(SRC,OUT)
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(f'Expected one anchor ({s.count(a)}): {a[:120]!r}')
    return s.replace(a,b,1)
STYLE=r"""<style id="ef632FullSceneSelectStyle">
/* A real full-screen Three scene, not a framed 3D preview. The controls are
   a compact translucent left rail; hero and town remain the game backdrop. */
#ef630HeroScene[hidden]{display:none!important}
#ef628GameMenu[data-ef630-screen=select]{padding:0!important;overflow:hidden!important;background:#101726}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroScene{position:fixed!important;inset:0!important;width:100%!important;height:100%!important;z-index:0;overflow:hidden;pointer-events:none;background:radial-gradient(ellipse at 55% 35%,#3b384b,#111b28 78%)}
#ef628GameMenu[data-ef630-screen=select] .ef628-frame{--ef632-rail:clamp(240px,27vw,340px);width:100%!important;height:100dvh!important;min-height:0!important;margin:0!important;padding:0!important;gap:0!important;position:relative;z-index:1;display:grid!important;grid-template-columns:var(--ef632-rail) minmax(0,1fr);grid-template-rows:auto minmax(0,1fr) auto auto;align-items:stretch;background:none!important;border:0!important;border-radius:0!important;box-shadow:none!important;pointer-events:none}
#ef628GameMenu[data-ef630-screen=select] .ef628-top{grid-column:1/-1;grid-row:1;padding:8px max(12px,env(safe-area-inset-right)) 8px max(12px,env(safe-area-inset-left));background:linear-gradient(180deg,#101724e8,#10172400);pointer-events:none;position:relative;z-index:3}
#ef628GameMenu[data-ef630-screen=select] .ef628-top button{pointer-events:auto;min-height:46px}
#ef628GameMenu[data-ef630-screen=select] #ef628Select{grid-column:1;grid-row:2;display:flex!important;flex-direction:column;gap:7px;min-width:0;min-height:0;overflow:auto;scrollbar-width:thin;overscroll-behavior:contain;padding:12px max(12px,env(safe-area-inset-left));background:linear-gradient(90deg,#101824e8,#101824b3 90%,#10182470);pointer-events:auto;position:relative;z-index:2}
#ef628GameMenu[data-ef630-screen=select] #ef628SelectTitle{font-size:clamp(21px,2.8vw,32px);line-height:1.13;text-shadow:0 2px 8px #000}
#ef628GameMenu[data-ef630-screen=select] #ef628Select>.ef628-split{display:flex!important;flex-direction:column;grid-template-columns:none!important;gap:8px}
#ef628GameMenu[data-ef630-screen=select] .ef628-section{background:none!important;border:0!important;border-radius:0!important;padding:0!important;gap:6px;box-shadow:none!important;min-width:0}
#ef628GameMenu[data-ef630-screen=select] .ef628-list{max-height:min(25vh,240px);padding:0;gap:5px}
#ef628GameMenu[data-ef630-screen=select] .ef628-row{min-height:46px;padding:8px 10px;background:#253142d9;line-height:1.2}
#ef628GameMenu[data-ef630-screen=select] .ef628-class{min-height:48px;padding:6px;gap:7px;background:#24303fe8;line-height:1.15}
#ef628GameMenu[data-ef630-screen=select] .ef628-class svg{width:31px;height:31px}
#ef628GameMenu[data-ef630-screen=select] #ef628Name{min-height:48px;width:100%;min-width:0}
#ef628GameMenu[data-ef630-screen=select] #ef628MenuStatus{grid-column:1;grid-row:3;background:#101824dc;min-height:20px;padding:4px 12px;font-size:12px;line-height:1.2;pointer-events:auto;z-index:2}
#ef628GameMenu[data-ef630-screen=select] #ef628MenuStatus:empty{min-height:0;padding:0}
#ef628GameMenu[data-ef630-screen=select] #ef628SelectFooter{grid-column:1;grid-row:4;display:grid!important;grid-template-columns:minmax(0,1fr)!important;gap:6px;margin:0!important;position:relative!important;min-width:0;padding:10px 12px max(14px,env(safe-area-inset-bottom));border-top:1px solid #c8a47466;border-radius:0;background:linear-gradient(90deg,#101824f5,#101824db);pointer-events:auto;z-index:3}
#ef628GameMenu[data-ef630-screen=select] #ef628StartGame{width:100%!important;min-width:0;min-height:48px;box-shadow:0 6px 20px #c08b4355}
#ef628GameMenu[data-ef630-screen=select] #ef628SelectFooter label{min-height:44px;font-size:12px;line-height:1.15;gap:6px}
#ef628GameMenu[data-ef630-screen=select] #ef630CurrentSelection{max-width:none;font-size:11px;line-height:1.2;overflow-wrap:anywhere}
#ef628GameMenu[data-ef630-screen=select] .ef628-footer{display:none!important}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview{position:fixed!important;top:64px;bottom:max(12px,env(safe-area-inset-bottom));left:calc(var(--ef632-rail) + 10px);right:12px;width:auto!important;height:auto!important;min-height:0!important;max-height:none!important;min-width:0;display:flex!important;flex-direction:column;justify-content:space-between;overflow:visible;pointer-events:none;border:0!important;border-radius:0!important;background:none!important;box-shadow:none!important;z-index:3;gap:0;grid-row:auto!important;grid-column:auto!important}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-stage-top{padding:6px 9px;min-height:0!important;background:linear-gradient(135deg,#101724b8,#10172400 88%);border-radius:6px;text-shadow:0 2px 5px #080d18;align-self:flex-start;max-width:95%}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroLabel{font-size:clamp(15px,2vw,20px);line-height:1.18;text-shadow:0 2px 6px #080d18}
#ef628GameMenu[data-ef630-screen=select] #ef630PreviewStatus{font-size:11px;line-height:1.2;text-shadow:0 2px 6px #080d18}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-stage-bottom{padding:6px;align-self:center;width:min(100%,260px);background:linear-gradient(0deg,#1017249c,transparent);margin-top:auto}
#ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-rotate button,#ef628GameMenu[data-ef630-screen=select] #ef630PreviewConnect{min-width:44px;min-height:44px;pointer-events:auto}
@media(max-width:700px){
 #ef628GameMenu[data-ef630-screen=select] .ef628-frame{--ef632-rail:clamp(142px,38vw,190px)}
 #ef628GameMenu[data-ef630-screen=select] .ef628-top{padding:5px 7px;gap:4px}
 #ef628GameMenu[data-ef630-screen=select] .ef628-top .ef628-brand{font-size:9px;letter-spacing:1.2px;max-width:52%}
 #ef628GameMenu[data-ef630-screen=select] .ef628-top button{font-size:11px;padding:6px 10px;min-height:44px}
 #ef628GameMenu[data-ef630-screen=select] #ef628Select{padding:9px 7px;gap:9px}
 #ef628GameMenu[data-ef630-screen=select] #ef628SelectTitle{font-size:21px}
 #ef628GameMenu[data-ef630-screen=select] #ef628Select .ef628-eyebrow{font-size:9px;letter-spacing:1.4px}
 #ef628GameMenu[data-ef630-screen=select] #ef628Select .ef628-note{font-size:10px;line-height:1.25}
 #ef628GameMenu[data-ef630-screen=select] #ef628Select h3{font-size:15px;line-height:1.2}
 #ef628GameMenu[data-ef630-screen=select] #ef628Select button{font-size:12px;min-height:44px;padding:6px 7px;white-space:normal}
 #ef628GameMenu[data-ef630-screen=select] .ef628-class{min-height:58px;padding:6px 5px;gap:5px}
 #ef628GameMenu[data-ef630-screen=select] .ef628-class svg{display:none}
 #ef628GameMenu[data-ef630-screen=select] .ef628-class span small{font-size:10px;line-height:1.15}
 #ef628GameMenu[data-ef630-screen=select] #ef628Name{padding:6px;font-size:16px}
 #ef628GameMenu[data-ef630-screen=select] #ef628MenuStatus{font-size:11px;padding:3px 7px}
 #ef628GameMenu[data-ef630-screen=select] #ef628SelectFooter{padding:7px 7px max(9px,env(safe-area-inset-bottom));gap:3px}
 #ef628GameMenu[data-ef630-screen=select] #ef628SelectFooter label{font-size:11px;min-height:44px}
 #ef628GameMenu[data-ef630-screen=select] #ef628StartGame{font-size:13px;min-height:48px;padding:5px 7px}
 #ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview{top:56px;left:calc(var(--ef632-rail) + 5px);right:6px;bottom:max(8px,env(safe-area-inset-bottom))}
 #ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-stage-top{padding:5px;max-width:100%}
 #ef628GameMenu[data-ef630-screen=select] #ef630HeroLabel{font-size:15px}
 #ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-rotate button{padding:6px 8px}
 #ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview .ef630-rotate small{font-size:9px;text-align:center}
}
@media(max-height:520px) and (orientation:landscape){#ef628GameMenu[data-ef630-screen=select] .ef628-frame{--ef632-rail:clamp(180px,29vw,240px)}#ef628GameMenu[data-ef630-screen=select] #ef630HeroPreview{top:48px}}
</style>"""
for name in ('index.html','modeler.html'):
    p=OUT/name;s=p.read_text()
    # Move canvas to direct dialog sibling alongside title canvas. Move view
    # status/rotate controls out of scrollable left rail; they remain overlay only.
    canvas='<div id="ef630HeroScene" aria-hidden="true"></div>'
    s=once(s,canvas,'')
    s=once(s,'<div id="ef630MainScene" aria-hidden="true"></div>','<div id="ef630MainScene" aria-hidden="true"></div><div id="ef630HeroScene" aria-hidden="true" hidden></div>')
    start=s.index('<section id="ef630HeroPreview"');end=s.index('</section>',start)+len('</section>');section=s[start:end];s=s[:start]+s[end:];section=section.replace('aria-label="Live hero preview"','aria-label="Character view controls" hidden',1)
    s=once(s,'<p id="ef628MenuStatus" role="status"',section+'\n<p id="ef628MenuStatus" role="status"')
    s=once(s,'<dialog id="ef628GameMenu" aria-labelledby="ef628MenuTitle">',STYLE+'<dialog id="ef628GameMenu" aria-labelledby="ef628MenuTitle">')
    s=once(s,'Create a hero, select your character and begin in Lanternreach.','Select or create a hero.')
    s=once(s,'Characters are saved in this browser. Game progress is not saved by this roster.','Local character roster only; game progress is separate.')
    s=once(s,'id="ef628Back" type="button">Back to main menu','id="ef628Back" type="button" aria-label="Back to main menu">Main menu')
    p.write_text(s)
p=OUT/'swrlz-engine-v11.552.js';s=p.read_text()
s=once(s,"q('ef630MainScene').hidden=which!=='main';dialog.setAttribute(","q('ef630MainScene').hidden=which!=='main';q('ef630HeroScene').hidden=which!=='select';q('ef630HeroPreview').hidden=which!=='select';dialog.setAttribute(")
# Full-screen lens composition reserves left overlay width, without moving
# original scenery/hero anchor. Rotation controls turn hero, not the town.
a=s.index("    if(selectKind==='town'){",s.index('function sceneSelect()'));b=s.index('    drift(embers,seconds,still);',a)
s=s[:a]+r'''    heroMount.rotation.y=-turn;
    const town=selectKind==='town',radius=portrait?5.40:(town?4.95:5.10),driftX=still?0:Math.sin(seconds*.16)*.045;
    const rail=Math.min(.48,Math.max(0,(get('ef628Select')?.clientWidth||0)/Math.max(1,host?.clientWidth||1)));
    camera.fov=portrait?46:42;camera.position.set(driftX,1.65,radius);
    const shift=Math.tan(camera.fov*Math.PI/360)*radius*camera.aspect*rail;
    camera.lookAt(-shift-(wanted==='aeloria'?(portrait?.16:.06):0),town?1.24:native?1.40:1.23,town?-.10:native?-.38:0);camera.updateProjectionMatrix();
''' +s[b:]
p.write_text(s)
