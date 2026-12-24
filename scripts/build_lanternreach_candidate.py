"""Build a separate Lanternreach candidate from the sealed v11.552 overlay."""
from pathlib import Path
import argparse
import subprocess
import shutil
from integrate_lanternreach_project_loading import integrate_project_loading
from integrate_emberfall_xr import integrate_emberfall_xr
from ovh_model_studio_environment_viewport import patch as viewport_patch
from ovh_texture_queue_candidate import patch as texture_patch, TEST as TEXTURE_TEST

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.deploy/engine-runtime/payload/overlay'
RUNTIME=ROOT/'projects/swrlz-forge-moba/runtime'
JS='swrlz-engine-v11.552.js'

def once(s,old,new):
    if s.count(old)!=1:
        raise ValueError('Missing or ambiguous anchor: '+old[:120])
    return s.replace(old,new,1)

def build(source):
    start='const ef194='
    hook='const ef194NativeTemplate='
    end='const se195='
    for marker in (start,hook,end):
        if source.count(marker)!=1:
            raise ValueError('Unexpected ARPG boundary: '+marker)
    a,b,c=map(source.index,(start,hook,end))
    assert a<b<c
    modules='\n'.join((RUNTIME/name).read_text('utf-8') for name in (
        'emberfall_native_actor.js','emberfall_collision.js',
        'emberfall_lanternreach.js','emberfall_arpg_v11_194.js'))
    hooks=source[b:c]
    if 'efInstallLanternreachLifecycle();' in source:
        # Published overlays already contain the integration hooks. Refresh only the runtime modules.
        start='// Native world projection. No additional renderer or animation loop.'
        if source.count(start)!=1 or hooks.count('if(template===efLanternreach.id)')!=1:
            raise ValueError('Unexpected integrated Lanternreach boundaries')
        a=source.index(start)
        if not a<source.index('const ef194=')<b:
            raise ValueError('Unexpected integrated module order')
        return source[:a]+modules+'\nefInstallLanternreachLifecycle();\n'+source[b:]
    hooks=once(hooks,'if(template!==ef194.id)',"""if(template===efLanternreach.id){if(dirty&&!force&&!confirm('Open Lanternreach and discard unsaved changes?'))return false;return efLoadLanternreach()}if(template!==ef194.id)""")
    source=source[:a]+modules+'\nefInstallLanternreachLifecycle();\n'+hooks+source[c:]
    return integrate_emberfall_xr(integrate_project_loading(source))

def integrate_emberfall_play_entry(source):
    # Request XR directly from the user gesture; start gameplay only after consent.
    # Preserve an already-running desktop session on failure or exit.
    source=once(source,
        'se181XR.session=requested;se191XRInstallLanding();',
        '''se181XR.session=requested;if(currentProject?.kind==="emberfall-arpg"&&!ef194.session){se181XR.emberfallEntryOwned=true;beginPlay();if(!ef194.session){if(playing)stopSession();throw Error("Emberfall gameplay initialization failed")}}se191XRInstallLanding();''')
    source=once(source,
        'function se192VRFrame(){if(!se181XR.session||!renderer.xr.isPresenting)return;',
        'function se192VRFrame(){if(!se181XR.session||!renderer.xr.isPresenting)return;if(ef194.session){se192PanelsVisible(false);for(const record of se181XR.controllers){if(record.ray)record.ray.visible=false;if(record.se192?.beam)record.se192.beam.visible=false;if(record.se192?.dot)record.se192.dot.visible=false}return;}')
    source=once(source,
        'function se192Select(record){',
        'function se192Select(record){if(ef194.session){const hit=se192Raycast(record);if(hit?.exit)void se181XRExit();return;}')
    source=once(source,
        'se181XR.session=null;se181XR.busy=false;se181XRLabel();',
        'se181XR.session=null;se181XR.busy=false;if(se181XR.emberfallEntryOwned){se181XR.emberfallEntryOwned=false;if(playing||simulating)stopSession()}se181XRLabel();')
    return source

def html_candidate(html):
    # The UI section uses this ID; a style element must not match its display:grid rule.
    html=once(html, '<style id="se513WeightStudio">', '<style id="se513WeightStudioCSS">')
    marker='/* Google Drive standalone model provider candidate; short-lived access tokens remain tab-session scoped. */'
    if html.count(marker)!=1:
        raise ValueError('Existing Drive provider missing or ambiguous')
    a=html.index(marker)
    b=html.index('</script>',a)
    provider=(RUNTIME/'project_google_drive_candidate.js').read_text('utf-8')
    assert '</script' not in provider.lower()
    html=html[:a]+provider+'\n'+html[b:]
    existing='data-project-template="emberfall-lanternreach"'
    if html.count(existing)==1:
        return html
    if existing in html:
        raise ValueError('Duplicate Lanternreach cards')
    anchor='data-project-template="emberfall-arpg"'
    if html.count(anchor)!=1:
        raise ValueError('Existing starter card missing or ambiguous')
    b=html.index('</button>',html.index(anchor))+len('</button>')
    card='<button class="project-card ef194-project-card" data-project-template="emberfall-lanternreach"><span class="project-icon">🏰</span><strong>Emberfall · Lanternreach</strong><span class="template-tag">TOWN EXPLORATION STARTER</span><p>Explore Lanternreach B08 as Nyxen. Connect Google Drive first.</p><span class="hint">Open Lanternreach</span></button>'
    return html[:b]+card+html[b:]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    out=args.output.resolve()
    if out.exists() or BASE.resolve() in out.parents:
        raise ValueError('Use a new candidate directory outside the sealed overlay')
    source=integrate_emberfall_play_entry(texture_patch(build(viewport_patch((BASE/JS).read_text('utf-8')))))
    pages={name:html_candidate((BASE/name).read_text('utf-8')) for name in ('index.html','modeler.html')}
    shutil.copytree(BASE,out)
    (out/JS).write_text(source,'utf-8')
    for name,html in pages.items():
        (out/name).write_text(html,'utf-8')
    subprocess.run(['node','--check',str(out/JS)],check=True)
    subprocess.run(['node','-e',TEXTURE_TEST,str(out/JS)],check=True)
    print('Lanternreach candidate built; functional validation still required.')

if __name__=='__main__':
    main()
