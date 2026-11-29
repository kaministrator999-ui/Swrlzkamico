#!/usr/bin/python3
"""Candidate UI coverage runner, not installed. Run as swrlz-deploy, not root."""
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
    errors=[]; missing=[]; shots={}; review_shots={}; coverage=[]; served={}; result={'mode':mode,'executionHost':socket.gethostname(),'browserExecutable':CHROMIUM,'origin':ORIGIN,'transport':'server filesystem through isolated browser routes; not authenticated HTTP','accountIntegrationVerified':False,'sandbox':True}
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
        page.on('dialog',lambda d:d.dismiss())
        def shot(name):
            page.wait_for_timeout(250)
            data=page.screenshot(timeout=25000,scale='css')
            require(data[:8]==b'\x89PNG\r\n\x1a\n','Expected PNG screenshot')
            require(int.from_bytes(data[16:20],'big')==viewport['width'] and int.from_bytes(data[20:24],'big')==viewport['height'],'Screenshot resolution mismatch')
            shots[name+'.png']=data
        def visible(selector):
            loc=page.locator(selector+':visible') if ',' not in selector else page.locator(selector)
            for i in range(min(loc.count(),100)):
                candidate=loc.nth(i)
                if candidate.is_visible() and candidate.is_enabled():
                    return candidate
            return None
        def click(selector):
            loc=visible(selector)
            require(loc is not None,'No enabled visible control: '+selector)
            loc.click(timeout=6000)
        def by_text(pattern,scope='#modelAtelierPanel'):
            loc=page.locator(scope+' button:visible, '+scope+' summary:visible').filter(has_text=re.compile(pattern,re.I))
            for i in range(min(loc.count(),100)):
                candidate=loc.nth(i)
                if candidate.is_enabled():return candidate
            return None
        def capture(name):
            page.wait_for_timeout(250)
            data=page.screenshot(type='jpeg',quality=76,timeout=15000,scale='css')
            require(data[:2]==b'\xff\xd8','Expected JPEG')
            review_shots['review/'+name+'.jpg']=data
        def step(name,operation):
            # A failed or missing action stays visible in the receipt. Never count
            # it as passed. Independent surfaces may still be reviewed.
            try:
                operation()
                capture(name)
                coverage.append({'surface':name,'status':'captured','image':'review/'+name+'.jpg','visualApproval':False})
            except Exception as e:
                coverage.append({'surface':name,'status':'blocked','error':str(e)[:500],'visualApproval':False})
                try:capture(name+'-failure')
                except Exception:pass
        def open_project_hub():
            if not page.locator('#projectHub').evaluate("el=>el.classList.contains('show')"):
                control=visible('#projectBtn')
                if control is None:
                    control=by_text(r'^Projects$')
                require(control is not None,'Visible Projects control missing')
                control.click(timeout=6000)
            page.wait_for_function("document.getElementById('projectHub').classList.contains('show')",timeout=10000)
        def open_view():
            if not page.locator('#se455ViewMenu').is_visible():click('#se455ViewButton')
        def camera_view(key):
            if key in ('front','right','three','top'):
                open_view()
                click('[data-se455-camera="'+key+'"]')
            else:click('[data-se430-view="'+key+'"]')
            page.wait_for_function("(v)=>window.SWYRL_ENGINE_MODEL_VIEW?.inspect?.()?.camera===v",arg=key,timeout=6000)
        def material_view():
            open_view();click('[data-se455-mode="shaded"]')
            page.wait_for_function("window.SWYRL_ENGINE_MODEL_VIEW?.inspect?.()?.mode==='shaded'",timeout=6000)
        def workspace(key):
            click('[data-se187-tab="'+key+'"]:visible, [data-se225-tab="'+key+'"]:visible')
            page.wait_for_function("(v)=>window.SWYRL_ENGINE_STUDIOS?.active?.()===v",arg=key,timeout=10000)
        def model_panel(label):
            control=by_text('^'+label+'$')
            require(control is not None,'Model workspace control unavailable: '+label)
            control.click(timeout=6000)
        def hide_inspector():
            control=by_text(r'^Hide inspector$')
            if control:control.click(timeout=6000)
            control=by_text(r'Hide bounds')
            if control:control.click(timeout=6000)
        def file_menu():
            click('#seAtelierExportMenu>summary')
            box=page.locator('#seAtelierExportMenu .se-export-options')
            require(box.is_visible(),'File menu hidden')
            r=box.bounding_box()
            require(r and r['x']>=-1 and r['x']+r['width']<=viewport['width']+1 and r['y']>=0 and r['y']+r['height']<=viewport['height']+1,'File menu outside viewport')
            require(page.locator('#se578ImportModel').is_visible(),'Native import action hidden')
        def file_close():
            if page.locator('#seAtelierExportMenu').evaluate('el=>el.open'):click('#seAtelierExportMenu>summary')
        def model_review():
            step('model-file',file_menu);file_close()
            step('model-material',material_view)
            hide_inspector()
            for key in ('front','right','back','left','three','top'):
                step('model-'+key,lambda key=key:camera_view(key))
            if not mobile:
                def detail(dx,dy):
                    camera_view('front')
                    canvas=visible('#modelAtelierViewport canvas')
                    require(canvas is not None,'Model canvas not visible')
                    r=canvas.bounding_box()
                    cx=r['x']+r['width']/2;cy=r['y']+r['height']/2
                    page.mouse.move(cx,cy);page.mouse.wheel(0,-420);page.wait_for_timeout(250)
                    page.keyboard.down('Shift')
                    try:
                        page.mouse.down()
                        page.mouse.move(cx+dx*r['width'],cy+dy*r['height'],steps=8)
                        page.mouse.up()
                    finally:
                        page.keyboard.up('Shift')
                for name,dx,dy in [('head',0,.32),('torso',0,.12),('feet',0,-.34),('left-hand',.34,.22),('right-hand',-.34,.22)]:
                    step('detail-'+name,lambda dx=dx,dy=dy:detail(dx,dy))
            camera_view('front')
            # Lab controls and tool families are inspected as distinct surfaces.
            for label in ('Rigging','Animation','Model'):
                step('lab-'+label.lower(),lambda label=label:model_panel(label))
            # Do not click destructive actions. These are category/flyout entry controls.
            for name in ('Meshes','Sculpt','Lasso','Topology','Face','Appearance','Motion','References','More'):
                def family(name=name):
                    control=by_text('^'+name+'$')
                    require(control is not None,'Tool family absent: '+name)
                    control.click(timeout=6000)
                step('tools-'+name.lower(),family)
            hide_inspector()
        def studio_review():
            # Isolated local browser context. No accounts, persistence or network writes.
            step('game-engine',lambda:workspace('game'))
            step('particle-studio',lambda:workspace('particles'))
            if page.locator('#se223Panel').is_visible():
                step('particle-controls',lambda:require(page.locator('#se223Create').is_visible(),'Create emitter not visible'))
            step('material-studio',lambda:workspace('materials'))
            for pane in ('library','texture','properties'):
                step('material-'+pane,lambda pane=pane:click('#se330MaterialTab-'+pane))
            step('return-modeling',lambda:workspace('modeler'))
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
            open_project_hub()
            step('projects-games',lambda:click('#se236StarterTab-games'))
            step('projects-models',lambda:click('#se236StarterTab-models'))
            if visible('#se170-tab-mine'):
                step('my-projects',lambda:click('#se170-tab-mine'))
                click('#se170-tab-starter')
            click('#se236StarterTab-models')
            card=page.locator('#se236StarterModels button[data-project-template="clean-topology-humanoid"]')
            card.wait_for(state='visible');card.scroll_into_view_if_needed()
            shot('starter-library')
            with page.expect_response(lambda r:r.url.startswith(ORIGIN+'/'+SCENE) and r.status==200,timeout=30000) as response:
                card.click()
            scene_hash=sha(response.value.body())
            require(scene_hash==sha(read(SCENE)),'Starter bytes differ')
            page.wait_for_function("window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().active===true&&!window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().busy&&!document.getElementById('projectHub').classList.contains('show')")
            shot('native-starter')
            model_review()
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
            if visible('#se355UVClose'):click('#se355UVClose')
            studio_review()
            require(not errors,'Browser errors: '+repr(errors[:5]))
            result.update(ok=True,realStarterCard=True,sceneSha256=scene_hash,labels=labels)
        except Exception as e:
            result.update(ok=False,error=str(e)[:1000])
            try:shot('failure')
            except Exception:pass
        finally:
            context.close();browser.close()
    result.update(errors=errors[:20],missing=missing[:30],served=served,durationMs=round((time.monotonic()-start)*1000),screenshots={k:sha(v) for k,v in shots.items()},visualScreenshots={k:sha(v) for k,v in review_shots.items()},coverage=coverage,visualApproval=False)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('receipt.json',json.dumps(result,indent=2))
        for k,v in {**shots,**review_shots}.items():z.writestr(k,v)
    raw=out.getvalue()
    require(len(raw)<=8*1024*1024,'QA evidence exceeds 8 MiB; split the review into smaller batches, never silently omit evidence')
    print('SWRLZ_ENGINE_QA_ZIP '+base64.b64encode(raw).decode(),flush=True)
    return 0 if result['ok'] else 1
if __name__=='__main__':sys.exit(main())
