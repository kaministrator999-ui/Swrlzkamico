#!/usr/bin/env python3
"""§E startup and starter library R01, source-only; native loaders are untouched."""
import argparse, hashlib, json, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
MARK='SE-STARTUP-TEMPLATES-R01'
def once(s,old,new):
    if s.count(old)!=1:
        raise ValueError('Startup R01 anchor changed: '+old[:95])
    return s.replace(old,new,1)

def patch_html(s):
    if MARK in s: raise ValueError('Startup templates R01 already applied')
    s=once(s,'<h1>§wyrl§ Engine</h1><p class="se476-lead">Connect your Google account, synchronize your projects, and restore your workspace before entering the editor.</p>',
        '<p class="seStartupEyebrow">§E / PROJECT WORKSPACE</p><h1>§wyrl§ Engine</h1><p class="se476-lead">Start a project, reopen something you saved, or continue in your current studio. Connect your Google account when you want to synchronize with §C.</p>')
    anchor='  <div class="se476-group" aria-label="Account sign in">'
    s=once(s,anchor,'''  <section id="seStartupQuickActions" aria-label="Find a project">
   <button type="button" id="seStartupBrowseStarters" disabled><span class="seStartupQuickIcon" aria-hidden="true">✦</span><span><strong>Browse starter projects</strong><small>Worlds, models and particle effects</small></span><span class="seStartupArrow" aria-hidden="true">→</span></button>
   <button type="button" id="seStartupBrowseSaved" disabled><span class="seStartupQuickIcon" aria-hidden="true">▤</span><span><strong>Browse my projects</strong><small>On-device, account and Drive library</small></span><span class="seStartupArrow" aria-hidden="true">→</span></button>
  </section>
'''+anchor)
    s=once(s,'<label class="se476-section-title" for="se476Projects">Projects</label>','<label class="se476-section-title" for="se476Projects">Resume or open saved project</label>')
    css=(HERE/'startup_templates_r01.css').read_text()
    js=(HERE/'startup_templates_r01.js').read_text()
    s=once(s,'</head>','<style id="seStartupTemplatesR01Style">\n/* '+MARK+' */\n'+css+'\n</style>\n</head>')
    return once(s,'</body>','<script id="seStartupTemplatesR01Script">\n'+js+'\n</script>\n</body>')

def build(source,output):
    if output.exists(): raise ValueError('Choose a new private output directory')
    shutil.copytree(source,output)
    for name in ('index.html','modeler.html'):
        f=output/name
        f.write_text(patch_html(f.read_text()))
    assert (output/'index.html').read_bytes()==(output/'modeler.html').read_bytes()
    assert (output/'swrlz-engine-v11.552.js').read_bytes()==(source/'swrlz-engine-v11.552.js').read_bytes()
    print(json.dumps({n:hashlib.sha256((output/n).read_bytes()).hexdigest() for n in ('index.html','modeler.html','swrlz-engine-v11.552.js')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    build(a.source.resolve(),a.output.resolve())
