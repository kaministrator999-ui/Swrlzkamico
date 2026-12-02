#!/usr/bin/python3
"""Fixed OVH §E browser QA. Run as swrlz-deploy, not root. No network credentials."""
import base64, hashlib, io, json, mimetypes, os, re, socket, sys, tempfile, time, zipfile
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright
LIVE=Path('/var/www/swrlz-engine')
SOURCE=Path('/srv/swrlz/source/.deploy')
ORIGIN='https://40.160.61.231'
SCENE='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
RUNTIME='swrlz-engine-v11.552.js'
CHROMIUM='/usr/bin/chromium'
def require(cond,msg):
    if not cond:raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def load_file(root,rel):
    path=root/rel
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file(),'Missing/unsafe asset: '+rel)
    require(path.stat().st_size<=16*1024*1024,'Asset too large: '+rel)
    return path.read_bytes()
def forge_evidence(page,shot):
    """Feature-specific captures; interaction outcomes never imply visual approval."""
    steps=[]
    def step(name,action,observe):
        status='SUCCESS';reason=''
        try:
            action()
            verdict=observe()
            if verdict is not True:raise RuntimeError(str(verdict or 'Expected state not observed'))
        except Exception as e:
            status='FAILED';reason=str(e)[:700]
        key=f'{len(steps)+1:02d}-{status}-{name}'
        capture_error=None
        filename=None
        try:filename=shot(key)
        except Exception as e:capture_error=str(e)[:700]
        steps.append({'feature':name,'status':status,'reason':reason,'screenshot':filename,'captureError':capture_error,'visualReview':'PENDING'})
    def visible(selector):
        return page.locator(selector).is_visible()
    def click(selector):
        page.locator(selector).click(timeout=8000)
    def text_button(text):
        return page.locator('#seModelForge').get_by_role('button',name=text,exact=True)
    def open_forge():
        if visible('#seModelForge'):return
        if visible('#seModelForgeBubble'):
            click('#seModelForgeBubble');return
        if not visible('#seModelWheel'):click('#seModelWheelLaunch')
        click('#seModelWheel [data-family="Studio"]')
        item=page.locator('#seModelWheel').get_by_role('button',name='Model Forge',exact=True)
        if not item.is_visible():click('#seModelWheel .se-wheel-page')
        item.click(timeout=8000)
    def load_matches():
        return page.evaluate("""()=>{const n=window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.snapshot?.();const input=document.querySelector('#seModelForge textarea');return !!n&&!!input&&JSON.stringify(JSON.parse(input.value))===JSON.stringify(n.document)}""")
    def rendered_matches():
        return page.evaluate("""()=>{const n=window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.snapshot?.();const ids=window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.ids?.();return !!n&&!!ids&&JSON.stringify(ids.sort())===JSON.stringify(n.document.parts.map(p=>p.id).sort())}""")
    def applied():
        return page.locator('#seModelForge [role="status"]').get_attribute('data-error')=='false' and load_matches() and rendered_matches()
    step('wheel-launch-present',lambda:None,lambda:visible('#seModelWheelLaunch'))
    step('wheel-opens',lambda:click('#seModelWheelLaunch'),lambda:visible('#seModelWheel'))
    def show_forge_item():
        if not visible('#seModelWheel'):click('#seModelWheelLaunch')
        click('#seModelWheel [data-family="Studio"]')
        item=page.locator('#seModelWheel').get_by_role('button',name='Model Forge',exact=True)
        if not item.is_visible():click('#seModelWheel .se-wheel-page')
    step('forge-button-present',show_forge_item,lambda:page.locator('#seModelWheel').get_by_role('button',name='Model Forge',exact=True).is_visible())
    step('forge-dialog-opens',open_forge,lambda:visible('#seModelForge') and not visible('#seModelWheel'))
    step('load-button-present',open_forge,lambda:text_button('Load').is_visible())
    step('load-complete-native-model',lambda:text_button('Load').click(timeout=8000),load_matches)
    step('apply-scene-button-present',open_forge,lambda:text_button('Apply scene').is_visible())
    step('apply-existing-scene',lambda:text_button('Apply scene').click(timeout=8000),applied)
    def revise():
        page.evaluate("""()=>{const input=document.querySelector('#seModelForge textarea');const d=JSON.parse(input.value);if(!d.parts.length)throw Error('Expected loaded model');d.name=(d.name||'Model')+' QA revision';d.parts[0].position[0]+=.05;window.__forgeQaExpected=JSON.stringify(d);input.value=JSON.stringify(d,null,2)}""")
        text_button('Apply scene').click(timeout=8000)
    def revision_matches():
        return applied() and page.evaluate("()=>JSON.stringify(window.SWYRL_ENGINE_MODEL_FORGE_NATIVE.snapshot().document)===window.__forgeQaExpected")
    step('apply-revision-in-place',revise,revision_matches)
    step('apply-same-revision-no-duplicates',lambda:text_button('Apply scene').click(timeout=8000),revision_matches)
    def invalid_duplicate():
        page.evaluate("""()=>{const input=document.querySelector('#seModelForge textarea');const d=JSON.parse(input.value);if(!d.parts.length)throw Error('Expected loaded model');window.__forgeQaBefore=JSON.stringify(window.SWYRL_ENGINE_MODEL_FORGE_NATIVE.snapshot().document);d.parts.push(structuredClone(d.parts[0]));input.value=JSON.stringify(d,null,2)}""")
        text_button('Apply scene').click(timeout=8000)
    step('duplicate-id-rejected-without-mutation',invalid_duplicate,lambda:page.locator('#seModelForge [role="status"]').get_attribute('data-error')=='true' and page.evaluate("()=>JSON.stringify(window.SWYRL_ENGINE_MODEL_FORGE_NATIVE.snapshot().document)===window.__forgeQaBefore") and rendered_matches())
    # The isolated test session is explicitly permitted to discard this invalid test input.
    def reload_source():
        page.evaluate("()=>{const input=document.querySelector('#seModelForge textarea');const n=window.SWYRL_ENGINE_MODEL_FORGE_NATIVE.snapshot();input.value=JSON.stringify(n.document,null,2)}")
        text_button('Load').click(timeout=8000)
    step('reload-current-source',reload_source,load_matches)
    step('minimize-forge',lambda:click('#seModelForge [aria-label="Minimize Model Forge"]'),lambda:visible('#seModelForgeBubble') and not visible('#seModelForge'))
    step('restore-forge',lambda:click('#seModelForgeBubble'),lambda:visible('#seModelForge') and load_matches())
    step('close-forge',lambda:click('#seModelForge [aria-label="Close Model Forge"]'),lambda:not visible('#seModelForge'))
    def new_blank():
        # Native new-blank action; this isolated browser has no account credentials.
        page.evaluate("()=>window.SWYRL_ENGINE_WORKSPACES.newBlankModel()")
    step('blank-native-scene',new_blank,lambda:page.evaluate("()=>window.SWYRL_ENGINE_MODEL_FORGE_NATIVE.snapshot()?.document.parts.length===0") and rendered_matches())
    step('blank-forge-template',open_forge,lambda:load_matches() and page.evaluate("()=>JSON.parse(document.querySelector('#seModelForge textarea').value).parts.length===0"))
    step('apply-empty-scene',lambda:text_button('Apply scene').click(timeout=8000),applied)
    return steps

def main():
    require(os.geteuid()!=0,'Never run browser as root')
    require(len(sys.argv) in (2,3) and sys.argv[1] in ('live','candidate'),'Invalid QA mode')
    mode=sys.argv[1]
    profile=sys.argv[2] if len(sys.argv)==3 else 'mobile'
    require(profile in ('mobile','desktop'),'Invalid browser profile')
    mobile=profile=='mobile'
    viewport={'width':412,'height':915} if mobile else {'width':2560,'height':1440}
    receipt_path=LIVE/'.swrlz-starter-receipt.json'
    if not receipt_path.exists():receipt_path=LIVE/'SOURCE.json'
    live_receipt=json.loads(receipt_path.read_text())
    assets={}
    for rel in ('modeler.html',RUNTIME,SCENE):
        data=load_file(LIVE,rel);record=live_receipt['assets'][rel]
        require(sha(data)==record['sha256'] and len(data)==record['bytes'],'Live receipt mismatch: '+rel)
    if mode=='candidate':
        for name, schema, allowed in (
            ('engine-runtime','swrlz-ovh-runtime-overlay-v1',{'index.html','modeler.html',RUNTIME,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}),
            ('engine-uv','swrlz-engine-uv-overlay-v1',{SCENE,'assets/models/clean-topology-humanoid-v11-554-uv-test.png','assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'})):
            root=SOURCE/name/'payload'
            manifest=json.loads((root/'manifest.json').read_text())
            require(manifest['schema']==schema and manifest['target']==str(LIVE),'Bad candidate manifest')
            require(set(manifest['assets'])==allowed,'Unexpected candidate paths')
            for rel,rec in manifest['assets'].items():
                data=load_file(root/'overlay',rel)
                require(sha(data)==rec['sha256'] and len(data)==rec['bytes'],'Candidate integrity mismatch: '+rel)
                assets[rel]=data
    def read(rel):
        return assets[rel] if rel in assets else load_file(LIVE,rel)
    errors=[]; missing=[]; shots={}; served={}; result={'mode':mode,'executionHost':socket.gethostname(),'browserExecutable':CHROMIUM,'origin':ORIGIN,'transport':'server filesystem through isolated browser routes; not authenticated HTTP','accountIntegrationVerified':False,'sandbox':True}
    result.update(profile=profile,viewport=viewport,deviceScaleFactor=1,isMobile=mobile,hasTouch=mobile)
    start=time.monotonic()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROMIUM,headless=True,chromium_sandbox=True,proxy={'server':'http://127.0.0.1:9','bypass':''},args=['--proxy-bypass-list=<-loopback>','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking'],timeout=20000)
        result['chromiumVersion']=browser.version
        context=browser.new_context(viewport=viewport,screen=viewport,is_mobile=mobile,has_touch=mobile,device_scale_factor=1,service_workers='block',accept_downloads=False)
        context.set_default_timeout(20000)
        def route(r):
            u=urlsplit(r.request.url)
            if u.scheme+'://'+u.netloc!=ORIGIN or r.request.method!='GET':
                r.abort();return
            rel=unquote(u.path).lstrip('/') or 'index.html'
            if not re.fullmatch(r'[A-Za-z0-9_. /§-]+',rel) or '..' in rel.split('/') or rel.startswith('.'):
                r.abort();return
            try:data=read(rel)
            except (OSError,RuntimeError):
                missing.append(rel);r.fulfill(status=404,body='Not found');return
            served[rel]=sha(data)
            mime={'.js':'text/javascript','.mjs':'text/javascript','.glb':'model/gltf-binary'}.get(Path(rel).suffix,mimetypes.guess_type(rel)[0] or 'application/octet-stream')
            r.fulfill(status=200,body=data,headers={'Content-Type':mime,'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
        context.route('**/*',route)
        context.route_web_socket('**/*',lambda ws:ws.close())
        page=context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)[:500]))
        page.on('popup',lambda p:p.close())
        forge_mode=b'candidate-15-model-forge-native-roundtrip' in read('modeler.html')
        def handle_dialog(d):
            if forge_mode and d.type=='confirm' and d.message.startswith('Start a blank untitled model?'):d.accept()
            else:d.dismiss()
        page.on('dialog',handle_dialog)
        def shot(name):
            page.wait_for_timeout(250)
            if forge_mode:
                # Keep every full-resolution screenshot inside the existing 8 MiB
                # transport boundary; do not weaken the server evidence limit.
                for quality in (92,84,72,60,48,36,25):
                    data=page.screenshot(timeout=25000,scale='css',type='jpeg',quality=quality)
                    if len(data)<=360*1024:
                        require(data.startswith(bytes.fromhex('ffd8')) and data.endswith(bytes.fromhex('ffd9')),'Expected JPEG screenshot')
                        filename=name+'.jpg';shots[filename]=data;return filename
                raise RuntimeError('Feature screenshot exceeds its evidence budget')
            data=page.screenshot(timeout=25000,scale='css')
            require(data[:8]==b'\x89PNG\r\n\x1a\n','Expected PNG screenshot')
            require(int.from_bytes(data[16:20],'big')==viewport['width'] and int.from_bytes(data[20:24],'big')==viewport['height'],'Screenshot resolution mismatch')
            filename=name+'.png';shots[filename]=data;return filename
        try:
            nav=page.goto(ORIGIN+'/modeler.html?serverqa=1',wait_until='domcontentloaded',timeout=60000)
            require(nav.status==200 and sha(nav.body())==sha(read('modeler.html')),'Entry mismatch')
            result['browserDisplay']=page.evaluate("()=>({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,screenWidth:screen.width,screenHeight:screen.height,touch:navigator.maxTouchPoints,coarse:matchMedia('(pointer: coarse)').matches,userAgent:navigator.userAgent})")
            if not mobile:
                display=result['browserDisplay']
                require(display['width']==2560 and display['height']==1440 and display['dpr']==1 and display['touch']==0 and not display['coarse'],'Desktop emulation mismatch')
            page.wait_for_function("!!window.SWRLZ_FORGE_BUILD?.version && !!window.SWYRL_ENGINE_UV_UNWRAP && !!window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready",timeout=60000)
            require(page.locator('#seChatFrame').count()==0,'Unexpected credentialed iframe on OVH')
            if page.locator('#se476StartupGate').is_visible():page.locator('#se476ContinueLocal').click()
            page.wait_for_function("document.getElementById('se476StartupGate')?.hidden===true && document.documentElement.classList.contains('se127-editor-ready')",timeout=45000)
            if page.locator('#seReleaseNotesDialog[open]').count():page.locator('#seReleaseNotesClose').click()
            page.evaluate("()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se236StarterTab-models').click()}")
            card=page.locator('#se236StarterModels button[data-project-template="clean-topology-humanoid"]')
            card.wait_for(state='visible');card.scroll_into_view_if_needed()
            shot('starter-library')
            with page.expect_response(lambda r:r.url.startswith(ORIGIN+'/'+SCENE) and r.status==200,timeout=30000) as response:
                card.click()
            scene_hash=sha(response.value.body())
            require(scene_hash==sha(read(SCENE)),'Starter bytes differ')
            page.wait_for_function("window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().active===true&&!window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().busy&&!document.getElementById('projectHub').classList.contains('show')")
            if forge_mode:
                result.update(featureEvidence=forge_evidence(page,shot),evidenceSchema='swrlz-feature-evidence-v1',visualApproval=False)
                result.update(ok=True,realStarterCard=True,sceneSha256=scene_hash)
            else:
                shot('native-starter')
                page.locator('#se355UVEditorOpen').click()
                page.locator('[data-se551="expand"]').click()
                shot('expanded-uv-default')
                page.locator('#se552UVHost [data-se552-regions]').check()
                page.wait_for_function("window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels>=1")
                labels=page.evaluate("window.SWYRL_ENGINE_UV_NUMBERING.inspect()")
                require(labels['enabled'] and labels['model'] and labels['labels']>=1,'UV numbering failed')
                shot('native-uv-numbered')
                page.locator('[data-se556-model]').uncheck()
                page.wait_for_function("window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels===0")
                page.locator('[data-se556-model]').check()
                page.locator('[data-se556-view]').click()
                page.wait_for_function("!document.getElementById('se552UVHost')&&window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels>=1")
                shot('native-numbered-model')
                require(not errors,'Browser errors: '+repr(errors[:5]))
                result.update(ok=True,realStarterCard=True,sceneSha256=scene_hash,labels=labels)
        except Exception as e:
            result.update(ok=False,error=str(e)[:1000])
            try:shot('failure')
            except Exception:pass
        finally:
            context.close();browser.close()
    result.update(errors=errors[:20],missing=missing[:30],served=served,durationMs=round((time.monotonic()-start)*1000),screenshots={k:sha(v) for k,v in shots.items()})
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('receipt.json',json.dumps(result,indent=2))
        for k,v in shots.items():z.writestr(k,v)
    raw=out.getvalue()
    require(len(raw)<=8*1024*1024,'QA evidence exceeds 8 MiB')
    print('SWRLZ_ENGINE_QA_ZIP '+base64.b64encode(raw).decode(),flush=True)
    return 0 if result['ok'] else 1
if __name__=='__main__':sys.exit(main())
