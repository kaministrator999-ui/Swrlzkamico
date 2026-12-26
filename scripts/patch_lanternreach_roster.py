import sys, shutil, subprocess
from pathlib import Path
src,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
e=(src/'swrlz-engine-v11.552.js').read_text()
h=(src/'modeler.html').read_text()
assert (src/'index.html').read_text()==h
def E(a,b):
 global e
 assert e.count(a)==1,(a[:100],e.count(a));e=e.replace(a,b,1)
def H(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a));h=h.replace(a,b,1)
# Separate solo Nyx starter; the two legacy dual-character previews remain unchanged.
E("const aeloriaTest=variant==='aeloria-b09',materialPass=variant==='guardian-b09'||aeloriaTest,upgraded=variant==='guardian'||variant==='guardian-b09';","const aeloriaTest=variant==='aeloria-b09',nyxSolo=variant==='nyx-b09',materialPass=variant==='guardian-b09'||aeloriaTest||nyxSolo,hasGuardian=variant==='guardian'||variant==='guardian-b09',upgraded=hasGuardian||nyxSolo;")
E("if(!['legacy','guardian','guardian-b09','aeloria-b09'].includes(variant))","if(!['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09'].includes(variant))")
E("if(aeloriaTest&&(!heroTextures.loaded||heroTextures.failed))throw Error('Aeloria texture validation failed');","if((aeloriaTest||nyxSolo)&&(!heroTextures.loaded||heroTextures.failed))throw Error('Selected hero texture validation failed');")
E("let guardianTextures=null;\n if(upgraded){","let guardianTextures=null;\n if(hasGuardian){")
E("  const location=efGuardianPlacement(collision);guardian.root.position.set(...location);\n  guardian.root.rotation.y=Math.atan2(hero.root.position.x-location[0],hero.root.position.z-location[2]);\n  root.add(guardian.root);\n  heroRun=efGuardianIdle(hero,efGuardianClips.run);\n  heroIdle=efGuardianIdle(hero,efGuardianClips.hero);\n  npcIdle=efGuardianIdle(guardian,efGuardianClips.guardian);","  heroRun=efGuardianIdle(hero,efGuardianClips.run);\n  heroIdle=efGuardianIdle(hero,efGuardianClips.hero);\n  if(hasGuardian){\n   const location=efGuardianPlacement(collision);guardian.root.position.set(...location);\n   guardian.root.rotation.y=Math.atan2(hero.root.position.x-location[0],hero.root.position.z-location[2]);\n   root.add(guardian.root);npcIdle=efGuardianIdle(guardian,efGuardianClips.guardian);\n  }")
E("else if(upgraded){heroIdle.reset();npcIdle.reset();}","else if(upgraded){heroIdle.reset();npcIdle?.reset();}")
E("  npcIdle.advance(dt);","  npcIdle?.advance(dt);")
# Save the exact solo variant in native refs rather than creating a mutable global hero preference.
E("aeloriaId:'emberfall-lanternreach-aeloria-movement-b09',prepared:null","aeloriaId:'emberfall-lanternreach-aeloria-movement-b09',nyxId:'emberfall-lanternreach-nyx-b09',prepared:null")
E("function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema,efLanternreachB09Refs.schema,efLanternreachAeloriaRefs.schema].includes(r.schema);}","const efLanternreachNyxRefs=Object.freeze(Object.fromEntries(Object.entries({...efLanternreachB09Refs,schema:'swyrl-lanternreach-assets-v5'}).filter(([k])=>k!=='guardian'&&k!=='guardianHash')));\nfunction efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema,efLanternreachB09Refs.schema,efLanternreachAeloriaRefs.schema,efLanternreachNyxRefs.schema].includes(r.schema);}")
E("refs=prepared?.variant==='aeloria-b09'?efLanternreachAeloriaRefs:","refs=prepared?.variant==='nyx-b09'?efLanternreachNyxRefs:prepared?.variant==='aeloria-b09'?efLanternreachAeloriaRefs:")
E("expected=ref.schema===efLanternreachAeloriaRefs.schema?efLanternreachAeloriaRefs:","expected=ref.schema===efLanternreachNyxRefs.schema?efLanternreachNyxRefs:ref.schema===efLanternreachAeloriaRefs.schema?efLanternreachAeloriaRefs:")
E("if(upgraded||refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema)","if(upgraded||refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema||refs[0].nativeAsset.schema===efLanternreachNyxRefs.schema)")
E("return refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema?'aeloria-b09':","return refs[0].nativeAsset.schema===efLanternreachNyxRefs.schema?'nyx-b09':refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema?'aeloria-b09':")
E("name:variant==='aeloria-b09'?'Emberfall · Lanternreach — Aeloria Movement Test'","name:variant==='nyx-b09'?'Emberfall · Lanternreach — Nyxen Exploration':variant==='aeloria-b09'?'Emberfall · Lanternreach — Aeloria Movement Test'")
E("...(variant==='aeloria-b09'?{assetRevision:","...(variant==='nyx-b09'?{assetRevision:'nyx-r11-town-b09-r2',movementTest:true,playableHero:'nyx'}:variant==='aeloria-b09'?{assetRevision:")
E("movementTest:true}:variant==='guardian-b09'","movementTest:true,playableHero:'aeloria'}:variant==='guardian-b09'")
E("name:variant==='guardian-b09'||variant==='aeloria-b09'?'Lanternreach B09'","name:['guardian-b09','aeloria-b09','nyx-b09'].includes(variant)?'Lanternreach B09'")
E("template===efLanternreach.materialId||template===efLanternreach.aeloriaId)","template===efLanternreach.materialId||template===efLanternreach.aeloriaId||template===efLanternreach.nyxId)")
E("efLoadLanternreach(template===efLanternreach.aeloriaId?","efLoadLanternreach(template===efLanternreach.nyxId?'nyx-b09':template===efLanternreach.aeloriaId?")
# Solo roster is exploration only; leave existing Nyx preview combat behavior untouched.
E("s.lanternreach?.variant==='aeloria-b09')return false;","s.lanternreach?.variant==='aeloria-b09'||s.lanternreach?.variant==='nyx-b09')return false;")
# Use the real starter loader, dirty-state confirmation, loading ticket and workspace lifecycle.
E("async function se183OpenStarter(template){","async function se183OpenStarter(template,rosterTitle){")
E('const title=choice?.querySelector("strong")?.textContent?.trim()||template||"starter";','const title=rosterTitle||choice?.querySelector("strong")?.textContent?.trim()||template||"starter";')
E('const cards=[...hub.querySelectorAll("button[data-project-template]")];for(const card of cards)card.disabled=true;','const cards=[...hub.querySelectorAll("button[data-project-template], #ef625HeroRoster button[data-lanternreach-hero]")];for(const card of cards)card.disabled=true;')
E('document.querySelectorAll("[data-project-template]").forEach(b=>b.onclick=()=>void se183OpenStarter(b.dataset.projectTemplate));','document.querySelectorAll("[data-project-template]").forEach(b=>b.onclick=()=>void se183OpenStarter(b.dataset.projectTemplate));document.querySelectorAll("#ef625HeroRoster button[data-lanternreach-hero]").forEach(b=>b.onclick=()=>void se183OpenStarter(b.dataset.lanternreachHero==="nyx"?efLanternreach.nyxId:efLanternreach.aeloriaId,b.dataset.lanternreachHero==="nyx"?"Lanternreach · Nyxen":"Lanternreach · Aeloria"));')
# Add a clearly independent, mobile-friendly roster panel. Buttons deliberately omit
# data-project-template so they cannot inadvertently become startup defaults.
roster='''<section id="ef625HeroRoster" aria-labelledby="ef625HeroTitle"><div class="ef625-roster-heading"><span class="template-tag">ACT I · SOUTHGATE B09</span><h3 id="ef625HeroTitle">Choose your hero</h3><p>Start a fresh solo Lanternreach exploration project. Connect your authorized Google Drive first. Your saved games and the existing character previews stay unchanged.</p></div><div class="ef625-hero-options"><button type="button" data-lanternreach-hero="nyx"><span class="ef625-hero-emblem" aria-hidden="true">✦</span><span><strong>Nyxen</strong><small>Void Duelist · agile locomotion</small><span class="ef625-hero-cta">Play as Nyxen →</span></span></button><button type="button" data-lanternreach-hero="aeloria"><span class="ef625-hero-emblem" aria-hidden="true">♜</span><span><strong>Aeloria</strong><small>Emberdrake · regal staff movement</small><span class="ef625-hero-cta">Play as Aeloria →</span></span></button></div><p class="ef625-roster-footnote">Movement and exploration test · no new combat or permanent character switch.</p></section>'''
H('<div class="project-grid"><button class="project-card den" data-project-template="glitch-dragons-den">','<div class="project-grid">'+roster+'<button class="project-card den" data-project-template="glitch-dragons-den">')
css='''<style id="ef625HeroRosterStyle">#projectHub #ef625HeroRoster{grid-column:1/-1;min-width:0;padding:14px;border:1px solid #87643b;border-radius:14px;background:radial-gradient(ellipse at 85% 0,#5e3f223d,transparent 60%),#171d2a;color:#eee6ff;text-align:left}#projectHub #ef625HeroRoster h3{font-size:19px;margin:5px 0;color:#fff1cc;line-height:1.2}#projectHub #ef625HeroRoster p{font-size:12px;line-height:1.45;margin:7px 0;color:#ded3e9}#projectHub .ef625-hero-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:9px}#projectHub .ef625-hero-options button{display:flex;align-items:center;text-align:left;gap:11px;min-width:0;min-height:82px;padding:12px;border:1px solid #9072af;border-radius:10px;background:linear-gradient(135deg,#39264f,#211d32);color:#fff;cursor:pointer}#projectHub .ef625-hero-options button[data-lanternreach-hero="aeloria"]{border-color:#b98a51;background:linear-gradient(135deg,#533029,#27212c)}#projectHub .ef625-hero-options button:hover{border-color:#f5d9a3}#projectHub .ef625-hero-options button:focus-visible{outline:3px solid #ffe0a7;outline-offset:2px}#projectHub .ef625-hero-options button:disabled{opacity:.55;cursor:wait}#projectHub .ef625-hero-emblem{display:grid;place-items:center;flex:0 0 40px;width:40px;height:40px;border-radius:50%;border:1px solid currentColor;color:#cbe0ff;background:#151524;font-size:24px}#projectHub button[data-lanternreach-hero="aeloria"] .ef625-hero-emblem{color:#ffc88f}#projectHub .ef625-hero-options strong{display:block;font-size:16px}#projectHub .ef625-hero-options small{display:block;font-size:11px;margin:4px 0 6px;color:#eee1e6}#projectHub .ef625-hero-cta{font-size:12px;font-weight:700;color:#ffe0a7}#projectHub #ef625HeroRoster .ef625-roster-footnote{font-size:11px;opacity:.9;margin-bottom:0}</style>'''
H('<style id="ef194ProjectCard">',css+'<style id="ef194ProjectCard">')
E("revision:'SE624'","revision:'SE625'")
E("badge.textContent='SE624 · '","badge.textContent='SE625 · '")
(out/'swrlz-engine-v11.552.js').write_text(e)
(out/'modeler.html').write_text(h)
(out/'index.html').write_text(h)
shutil.copytree(src/'assets',out/'assets',dirs_exist_ok=True)
subprocess.run(['node','--check',str(out/'swrlz-engine-v11.552.js')],check=True)
