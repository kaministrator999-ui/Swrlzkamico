#!/usr/bin/env python3
"""Chromium geometry, history, gestures, shortcuts and actual live guest smoke."""
import sys,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,args=["--disable-dev-shm-usage"])
    try:
        if "--live" in sys.argv:
            page=browser.new_page(viewport={"width":393,"height":740})
            page.goto("http://127.0.0.1:8766/",wait_until="domcontentloaded",timeout=30000)
            page.locator("#swWheelyLaunch").click(timeout=15000)
            assert page.locator("#swWheely").is_visible()
            page.wait_for_timeout(450)
            # Fresh isolated guest only. Capture wheel region, never the account or conversation background.
            if page.locator(".sw-wheel-card:visible").count()==0:
                raw=page.locator(".sw-wheel-stage").screenshot(type="jpeg",quality=78)
                print("SWRLZ_WHEELY_LIVE_GUEST_JPEG",base64.b64encode(raw).decode(),flush=True)
            page.locator(".sw-wheel-core").click()
            page.locator("#swWheely").wait_for(state="hidden")
            assert page.locator("#menuButton").count()==1 and not page.locator("#menuButton").is_visible()
            assert page.locator("body.sw-spectral").count()==1
            title=page.locator("#topThreadTitle").bounding_box()
            notch=page.locator("#swWheelyLaunch").bounding_box()
            status=page.locator(".top-status").bounding_box()
            assert title["x"]+title["width"]<=notch["x"]+1 and notch["x"]+notch["width"]<=status["x"]+1,(title,notch,status)
            page.wait_for_timeout(350)
            # Isolated guest. Full-frame screenshot uses DOM-only demo copy, never real account or message content.
            page.evaluate("""()=>{const list=document.querySelector('.message-list');if(!list)throw Error('missing message list');list.replaceChildren();const card=document.createElement('section');card.className='first-run-welcome rendered-message';for(const [tag,cls,txt] of [['div','first-run-kicker','First conversation'],['h2','first-run-title','Welcome to the Dragon Den.'],['p','first-run-copy','I’m §wyrlz, your Glitch Dragon Kompanion. Start chatting whenever you are ready.'],['p','first-run-hint','Profile, preferences and companion settings are available from Settings.']]){const el=document.createElement(tag);el.className=cls;el.textContent=txt;card.append(el)}list.append(card);document.querySelector('#topThreadTitle').textContent='New conversation';document.querySelector('#prompt').value=''}""")
            page.wait_for_timeout(400)
            print("SWRLZ_SPECTRAL_GUEST_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=75)).decode(),flush=True)
            page.set_viewport_size({"width":1280,"height":800})
            page.wait_for_timeout(250)
            welcome=page.locator(".first-run-welcome").bounding_box()
            assert welcome["width"]<=601 and abs(welcome["x"]+welcome["width"]/2-640)<=12,welcome
            assert page.locator("#topThreadTitle").evaluate("e=>getComputedStyle(e).textAlign")=="left"
            print("SWRLZ_SPECTRAL_DESKTOP_LAYOUT_OK",flush=True)
            print("SWRLZ_SPECTRAL_DESKTOP_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=75)).decode(),flush=True)
            page.set_viewport_size({"width":393,"height":740})
            # Use the real guest DOM and styles; never send or persist demo messages.
            page.evaluate("""()=>{const list=document.querySelector('.message-list');list.querySelector('.first-run-welcome')?.remove();const user=document.createElement('article');user.className='user-message rendered-message';user.innerHTML='<div class="user-meta">You</div><div class="user-bubble">Can we make the interface look like the spectral dragon wheel?</div><div class="user-avatar-fallback">Y</div>';list.append(user);const a=document.querySelector('#assistantTemplate')?.cloneNode(true)||document.createElement('article');a.removeAttribute('id');a.removeAttribute('aria-hidden');a.className='message assistant-message rendered-message visible';if(!a.querySelector('.assistant-body'))a.innerHTML='<div class="assistant-head"><img class="kompanion-icon" src="/chat/§wyrlz/assets/kompanion.png" alt=""><div class="assistant-name">§wyrlz</div></div><div class="assistant-body"></div>';a.querySelector('.assistant-body').textContent='The spectral header and composer now share the same luminous frame, curved energy lines and violet-cyan accents.';const details=document.createElement('details');details.className='message-evidence';details.innerHTML='<summary>Evidence / provenance</summary><div class="message-evidence-body">Demonstration source only.</div>';a.append(details);const actions=document.createElement('div');actions.className='assistant-actions';actions.innerHTML='<button type="button" class="copy-response">Copy</button>';a.append(actions);list.append(a);document.querySelector('#topThreadTitle').textContent='Spectral design';document.querySelector('#chatViewport').scrollTop=0}""")
            page.wait_for_timeout(400)
            # Synthetic mobile history only. Compare the installed base theme
            # and the scroll rules on the same machine, without network writes.
            metrics=page.evaluate("""async()=>{
              const list=document.querySelector('#messageList'),v=document.querySelector('#chatViewport');
              const template=list.querySelector('.assistant-message.rendered-message');
              const rows=Array.from({length:80},(_,i)=>{
                const n=template.cloneNode(true);
                const body=n.querySelector('.assistant-body');
                body.textContent=('Chat reply '+i+'. Inspection and geometry details. ').repeat(6+i%10);
                if(i%8===0){
                  const pre=document.createElement('pre'),code=document.createElement('code');
                  code.textContent='x'.repeat(260000);pre.hidden=true;pre.append(code);body.append(pre);
                }
                return n;
              });
              const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
              const result={};
              const style=[...document.querySelectorAll('style')].find(s=>s.textContent.includes('Keep chat history laid out'));
              const full=style.textContent;
              try{
                style.textContent=full.split('/* Keep chat history laid out')[0];
                list.append(...rows);
                for(const mode of ['base','updated']){
                  if(mode==='updated')style.textContent=full;
                  v.scrollTop=0;await frame();await frame();
                  const first=rows[0].querySelector('.assistant-body'),last=rows.at(-1);
                  const before=v.scrollHeight;
                  const samples=[];
                  let prev=await frame(),skipped=0,turn=0;
                  for(let i=1;i<=48;i++){
                    v.scrollTop=(before-v.clientHeight)*(1-Math.abs(24-i)/24);
                    const now=await frame();if(i===24)turn=v.scrollTop;samples.push(now-prev);prev=now;
                    const node=document.elementFromPoint(v.getBoundingClientRect().left+v.clientWidth/2,v.getBoundingClientRect().top+v.clientHeight/2);
                    if(node?.closest('.rendered-message')?.checkVisibility?.({contentVisibilityAuto:true})===false)skipped++;
                  }
                  samples.sort((a,b)=>a-b);
                  result[mode]={visibility:getComputedStyle(last).contentVisibility,blur:getComputedStyle(first).backdropFilter,
                    turn,drift:v.scrollHeight-before,median:Math.round(samples[23]),total:Math.round(samples.reduce((a,b)=>a+b,0)),p95:Math.round(samples[45]),skipped,top:v.scrollTop};
                }
                let scans=0;
                const original=list.querySelectorAll;
                try{
                  list.querySelectorAll=function(q){if(q.includes('pre code'))scans++;return original.call(this,q)};
                  for(let i=0;i<8;i++){rows[0].querySelector('.assistant-body').textContent='Progress '+i;await Promise.resolve()}
                }finally{delete list.querySelectorAll}
                result.historyScans=scans;
                return result;
              }finally{style.textContent=full;rows.forEach(n=>n.remove());v.scrollTop=0}
            }""")
            print("SWRLZ_CHAT_SCROLL_TEST",metrics,flush=True)
            assert metrics["updated"]["visibility"]=="visible" and metrics["updated"]["blur"]=="none"
            assert metrics["updated"]["turn"]>2000 and metrics["updated"]["top"]<5
            page.wait_for_function("!document.body.classList.contains('sw-reading-motion')",timeout=3000)
            assert metrics["historyScans"]==0 and metrics["updated"]["skipped"]==0
            for selector in (".sw-crown-art",".sw-dock-art",".sw-input-art"):
                assert page.locator(selector).count()==1
                assert page.locator(selector).evaluate("e=>getComputedStyle(e).pointerEvents")=="none"
            assert page.locator("#chatViewport").bounding_box()["y"]>=page.locator("#topEdge").bounding_box()["y"]+page.locator("#topEdge").bounding_box()["height"]
            page.locator(".message-evidence summary").click()
            assert page.locator(".message-evidence").evaluate("e=>e.open")
            page.locator(".message-evidence summary").click()
            page.locator("#prompt").fill("Demo input")
            assert page.locator("#prompt").input_value()=="Demo input"
            page.locator("#prompt").fill("Demo line\n"*7)
            page.wait_for_function("""()=>{const v=document.querySelector('#chatViewport').getBoundingClientRect(),f=document.querySelector('#composerShell').getBoundingClientRect();return v.bottom<=f.top+1}""",timeout=2500)
            shell=page.locator("#composerShell").bounding_box()
            view=page.locator("#chatViewport").bounding_box()
            assert view["y"]+view["height"]<=shell["y"]+1,(view,shell)
            print("SWRLZ_SPECTRAL_MULTILINE_OK",flush=True)
            page.locator("#prompt").fill("")
            page.locator("#prompt").blur()
            print("SWRLZ_SPECTRAL_CHAT_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=80)).decode(),flush=True)
            page.locator("#composerCollapse").click()
            page.wait_for_timeout(350)
            assert page.locator("#composerShell").evaluate("e=>e.classList.contains('collapsed')")
            page.locator("#composerCollapse").click()
            page.wait_for_timeout(350)
            assert not page.locator("#composerShell").evaluate("e=>e.classList.contains('collapsed')")
            for width,height in [(360,640),(868,393)]:
                page.set_viewport_size({"width":width,"height":height})
                page.wait_for_timeout(160)
                notch=page.locator("#swWheelyLaunch").bounding_box();title=page.locator("#topThreadTitle").bounding_box();status=page.locator(".top-status").bounding_box()
                assert title["x"]+title["width"]<=notch["x"]+1 and notch["x"]+notch["width"]<=status["x"]+1,(width,title,notch,status)
                assert page.locator("#sendButton").is_visible()
                print("SWRLZ_SPECTRAL_COMPACT_JPEG",width,height,base64.b64encode(page.screenshot(type="jpeg",quality=76)).decode(),flush=True)
            page.set_viewport_size({"width":393,"height":740})
            print("SWRLZ_SPECTRAL_CHASSIS_OK",flush=True)
            page.locator("#swWheelyLaunch").click()
            page.locator(".sw-utility-tab[data-mode=tools]").click()
            page.wait_for_timeout(350)
            assert page.locator(".sw-wheel-controls .sw-wheel-shortcut:visible").count()==4
            print("SWRLZ_WHEELY_TOOLS_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=78)).decode(),flush=True)
            with page.expect_file_chooser() as chooser:
                page.get_by_role("button",name="Upload file",exact=True).click()
            chooser.value.set_files({"name":"demo.txt","mimeType":"text/plain","buffer":b"demo attachment test"})
            page.locator(".sw-attachment-row").wait_for()
            assert "demo.txt" in page.locator(".sw-attachment-tray").inner_text()
            page.locator("#swWheely").wait_for(state="hidden")
            page.wait_for_timeout(120)
            print("SWRLZ_WHEELY_ATTACHMENT_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=78)).decode(),flush=True)
            page.get_by_role("button",name="Remove demo.txt").click()
            assert not page.locator(".sw-attachment-tray").is_visible()
            page.locator("#swWheely").wait_for(state="hidden")
            page.locator("#swWheelyLaunch").click()
            page.locator(".sw-utility-tab[data-mode=tools]").click()
            with page.expect_file_chooser() as chooser:
                page.get_by_role("button",name="Upload image",exact=True).click()
            import struct,zlib
            def png_chunk(tag,data):return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
            png=bytes.fromhex("89504e470d0a1a0a")+png_chunk(b"IHDR",struct.pack(">IIBBBBB",96,96,8,2,0,0,0))+png_chunk(b"IDAT",zlib.compress((b"\x00"+b"\x80\x60\xe0"*96)*96))+png_chunk(b"IEND",b"")
            assert page.locator("#swWheelyPickimage").get_attribute("multiple") is not None
            chooser.value.set_files([{"name":name,"mimeType":"image/png","buffer":png} for name in ("demo.png","second.png","third.png","fourth.png")])
            page.locator(".sw-attachment-thumb").nth(3).wait_for()
            assert page.locator(".sw-attachment-thumb").count()==4
            for width,height in [(360,640),(393,740),(868,393),(1280,800)]:
                page.set_viewport_size({"width":width,"height":height})
                page.wait_for_timeout(120)
                box=page.locator(".sw-attachment-rows").bounding_box()
                for el in page.locator(".sw-attachment-row").all():
                    b=el.bounding_box()
                    assert b["x"]>=box["x"]-1 and b["x"]+b["width"]<=box["x"]+box["width"]+1,(width,b,box)
                    assert b["y"]>=0 and b["y"]+b["height"]<=height,(width,b)
                assert page.locator("#sendButton").is_visible()
            page.set_viewport_size({"width":393,"height":740})
            assert "sign in for vision" in page.locator(".sw-attachment-tray").inner_text()
            page.locator("#swWheely").wait_for(state="hidden")
            page.wait_for_timeout(120)
            print("SWRLZ_WHEELY_IMAGE_PREVIEW_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=78)).decode(),flush=True)
            page.get_by_role("button",name="Remove demo.png").click()
            assert page.locator(".sw-attachment-thumb").count()==3
            for name in ("second.png","third.png","fourth.png"):
                page.get_by_role("button",name="Remove "+name).click()
            assert not page.locator(".sw-attachment-tray").is_visible()
            print("SWRLZ_WHEELY_MULTI_IMAGE_OK",flush=True)
            page.locator("#swWheely").wait_for(state="hidden")
            assert page.locator("#swWheelyPickcamera").get_attribute("capture")=="environment"
            print("SWRLZ_WHEELY_ATTACHMENT_PICKERS_OK",flush=True)
            # Source-only inventory, no account data or credentials.
            import ast
            root=Path("/srv/swrlz/staging/chat-ovh-preview")
            for path in [root/"station.py",root/"chat_vision.py"]:
                if path.is_file():
                    module=ast.parse(path.read_text())
                    routes=sorted({n.value for n in ast.walk(module) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith("/api/") and any(k in n.value.lower() for k in ("vision","upload","file")) and len(n.value)<150})
                    print("SWRLZ_WHEELY_ATTACHMENT_ROUTE_INVENTORY",path.name,routes,flush=True)
            page.locator("#swWheelyLaunch").click()
            page.locator(".sw-utility-tab[data-mode=tools]").click()
            page.locator(".sw-wheel-manage-action").click()
            assert page.locator("body.menu-open").count()==1
            page.keyboard.press("Escape")
            page.locator("body.menu-open").wait_for(state="detached")
            page.locator("#swWheely").wait_for(state="hidden")
            page.locator("#swWheelyLaunch").click()
            page.locator(".sw-utility-tab[data-mode=tools]").click()
            page.locator(".sw-wheel-manage-action").click()
            page.locator("#swManageDismiss").click()
            page.locator("body.menu-open").wait_for(state="detached")
            # Inspect only capability metadata from the existing loopback inference service.
            import urllib.request,json
            try:
                with urllib.request.urlopen("http://127.0.0.1:16947/props",timeout=3) as response:
                    props=json.load(response)
                print("SWRLZ_VISION_RUNTIME_PROPS",json.dumps({k:props[k] for k in ("modalities","is_multimodal","vision","supports_vision") if k in props}),flush=True)
                with urllib.request.urlopen("http://127.0.0.1:16947/v1/models",timeout=3) as response:
                    modeldata=json.load(response)
                print("SWRLZ_VISION_RUNTIME_MODELS",json.dumps([{k:m[k] for k in ("id","modalities","capabilities") if k in m} for m in modeldata.get("data",[])][:4]),flush=True)
            except Exception as exc:
                print("SWRLZ_VISION_RUNTIME_UNAVAILABLE",type(exc).__name__,flush=True)
            # Resource headroom only; no credentials or private data.
            import shutil
            mem={}
            for line in Path("/proc/meminfo").read_text().splitlines():
                key,_,value=line.partition(":")
                if key in ("MemTotal","MemAvailable","SwapTotal","SwapFree"):mem[key]=int(value.strip().split()[0])*1024
            print("SWRLZ_VISION_CAPACITY",json.dumps({"memory_bytes":mem,"free_disk_bytes":shutil.disk_usage("/srv/swrlz").free}),flush=True)
            # No environment variables, credentials, private history or file contents.
            for base in (Path("/srv/swrlz/models"),Path("/srv/swrlz/runtime/models"),root):
                if base.is_dir():
                    files=[]
                    for pattern in ("*mmproj*.gguf","*/*mmproj*.gguf","*.gguf","*/*.gguf"):
                        files.extend((p.name,p.stat().st_size) for p in base.glob(pattern) if p.is_file() and not p.is_symlink())
                    print("SWRLZ_VISION_MODEL_INVENTORY",base.name,json.dumps(sorted(set(files))[:30]),flush=True)
            print("SWRLZ_SPECTRAL_HEADER_MANAGE_OK",flush=True)
            print("SWRLZ_WHEELY_LIVE_BROWSER_OK",flush=True)
        else:
            for w,h in [(393,740),(360,640),(868,393),(1280,800)]:
                page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
                page.set_content('<meta name="viewport" content="width=device-width,initial-scale=1"><body style="background:#0e0c16"><button id="menuButton">Menu</button><div id="history"></div><form id="composer"><textarea id="prompt"></textarea></form></body>')
                page.add_style_tag(content=(D/"wheely.css").read_text())
                page.add_script_tag(content=(D/"wheely.js").read_text())
                page.evaluate("""()=>{window.calls=[];const threads=window.historyFixture=Array.from({length:24},(_,i)=>({id:'t'+i,pinned:i===23,title:['Server status','Synthia model','UV mapping','Engine studio','Game design','Google sign-in'][i%6]+' '+i,messages:[{role:'user',text:i===23?'@render character named Aelith':'Question'},{role:'assistant',createdAt:Date.UTC(2026,11,17,12,30)-i*3600000,text:'Latest response for conversation '+i+' — a preview of the actual last answer.'}]})).reverse();window.testWheel=installWheely({attachments:{scope:()=>window.testScope||'account:t0',account:()=>window.testOwner||'account',canVision:()=>true},threads:()=>threads,active:()=>'t0',historyNode:document.querySelector('#history'),closeOther:()=>{},newChat:()=>calls.push('new'),settings:()=>calls.push('settings'),profile:()=>calls.push('profile'),select:id=>calls.push(id)})}""")
                page.locator("#swWheelyLaunch").click();page.wait_for_timeout(450)
                assert page.locator(".sw-wheel-card:visible").count()>=3
                assert page.locator(".sw-wheel-preview:visible").count()==page.locator(".sw-wheel-card:visible").count()
                assert page.locator(".sw-wheel-preview:visible").first.inner_text().startswith("Latest response")
                assert page.locator(".sw-wheel-card.sw-current:visible").count()==1
                assert page.locator(".sw-wheel-preview.sw-current:visible").count()==1
                assert page.locator(".sw-wheel-card.sw-focused:visible").count()==1
                for el in page.locator(".sw-wheel-card:visible,.sw-wheel-preview:visible").all():
                    r=el.bounding_box();assert r["x"]>=-1 and r["y"]>=-1 and r["x"]+r["width"]<=w+1 and r["y"]+r["height"]<=h+1,(w,h,r)
                cards=page.locator(".sw-wheel-card:visible,.sw-wheel-preview:visible").all()
                boxes=[el.bounding_box() for el in cards]
                for i,a in enumerate(boxes):
                    for b in boxes[i+1:]:
                        overlap_x=min(a["x"]+a["width"],b["x"]+b["width"])-max(a["x"],b["x"])
                        overlap_y=min(a["y"]+a["height"],b["y"]+b["height"])-max(a["y"],b["y"])
                        assert overlap_x<=1 or overlap_y<=1,(w,h,a,b)
                def visible_ids():
                    return page.locator(".sw-wheel-card:visible").evaluate_all("cards=>cards.sort((a,b)=>a.getBoundingClientRect().x-b.getBoundingClientRect().x).map(c=>c.dataset.threadId)")
                ids=visible_ids()
                assert ids==["t"+str(i) for i in range(len(ids))],ids
                assert page.locator('.sw-wheel-card[data-thread-id="t0"] .sw-wheel-meta').first.evaluate("e=>e.textContent.includes('2026')&&e.textContent.includes(':')&&e.scrollWidth<=e.clientWidth+1")
                page.keyboard.press("ArrowLeft")
                assert visible_ids()==ids
                page.keyboard.press("End");page.keyboard.press("ArrowRight")
                assert visible_ids()[-1]=="t23"
                page.keyboard.press("Home")
                assert visible_ids()==ids
                raw=page.screenshot(type="jpeg",quality=78)
                print("SWRLZ_WHEELY_SYNTHETIC_JPEG",w,h,base64.b64encode(raw).decode(),flush=True)
                # Inspect intermediate positions while rotation is moving, not only the snapped state.
                stage=page.locator(".sw-wheel-stage").bounding_box()
                page.mouse.move(stage["x"]+stage["width"]*.8,stage["y"]+stage["height"]*.5)
                for delta in (22,22,22,22,22,-22,-22,-22,-22,-22):
                    page.mouse.wheel(0,delta)
                    page.wait_for_timeout(25)
                    boxes=page.locator(".sw-wheel-card:visible,.sw-wheel-preview:visible").evaluate_all("els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.right,r.bottom]})")
                    for i,a in enumerate(boxes):
                        assert a[0]>=-1 and a[1]>=-1 and a[2]<=w+1 and a[3]<=h+1,(w,h,a)
                        for b in boxes[i+1:]:
                            assert min(a[2],b[2])-max(a[0],b[0])<=1 or min(a[3],b[3])-max(a[1],b[1])<=1,(w,h,a,b)
                print("SWRLZ_WHEELY_ROTATION_OK",w,h,flush=True)
                page.locator(".sw-utility-tab[data-mode=tools]").click()
                page.wait_for_timeout(150)
                assert page.locator(".sw-wheel-shortcut:visible").count()==4
                tab=page.locator(".sw-utility-tabs").bounding_box()
                assert tab["x"]>=0 and tab["y"]>=0 and tab["x"]+tab["width"]<=w and tab["y"]+tab["height"]<=h+1,tab
                for item in page.locator(".sw-wheel-card:visible,.sw-wheel-preview:visible").all():
                    b=item.bounding_box()
                    assert min(tab["x"]+tab["width"],b["x"]+b["width"])-max(tab["x"],b["x"])<=1 or min(tab["y"]+tab["height"],b["y"]+b["height"])-max(tab["y"],b["y"])<=1,(tab,b)
                print("SWRLZ_WHEELY_TOOLS_SYNTHETIC_JPEG",w,h,base64.b64encode(page.screenshot(type="jpeg",quality=78)).decode(),flush=True)
                page.locator(".sw-utility-tab[data-mode=navigation]").click()
                page.keyboard.press("ArrowRight");page.wait_for_timeout(150)
                assert page.locator(".sw-wheel-card.sw-focused:visible").count()==1
                assert page.locator(".sw-wheel-preview.sw-focused:visible").count()==1
                assert page.locator(".sw-wheel-link.sw-focused:visible").count()==1
                page.locator('[aria-label="Search"][class*="sw-wheel-shortcut"]').click()
                page.locator(".sw-wheel-search input").fill("Aelith")
                assert visible_ids()==["t23"]
                page.locator(".sw-wheel-search input").fill("conversation 23")
                assert page.locator(".sw-wheel-card:visible").count()==1
                page.locator(".sw-wheel-card:visible").click()
                assert page.evaluate("calls.at(-1)")=="t23"
                page.locator("#swWheely").wait_for(state="hidden")
                page.locator("#swWheelyLaunch").click();page.get_by_role("button",name="New chat",exact=True).click()
                assert page.evaluate("calls.at(-1)")=="new"
                page.locator("#swWheely").wait_for(state="hidden")
                page.locator("#swWheelyLaunch").click();page.get_by_role("button",name="Settings",exact=True).click()
                assert page.evaluate("calls.at(-1)")=="settings"
                if w==393:
                    page.locator("#swWheely").wait_for(state="hidden")
                    page.locator("#swWheelyLaunch").click()
                    page.locator(".sw-utility-tab[data-mode=tools]").click()
                    with page.expect_file_chooser() as chooser:
                        page.get_by_role("button",name="Upload file",exact=True).click()
                    chooser.value.set_files([{"name":"demo.txt","mimeType":"text/plain","buffer":b"test source data"},{"name":"sample.json","mimeType":"application/json","buffer":b'{"demo":true}'}])
                    page.locator(".sw-attachment-row").nth(1).wait_for()
                    draft=page.evaluate("()=>testWheel.attachment.prepare('Please review')")
                    assert draft["ok"] and "test source data" in draft["text"] and "sample.json" in draft["text"]
                    assert page.evaluate("()=>!testWheel.attachment.prepare('x'.repeat(16000)).ok")
                    page.evaluate("()=>{window.testScope='account:t1';testWheel.attachment.reconcile()}")
                    assert not page.locator(".sw-attachment-tray").is_visible()
                    page.locator("#swWheelyPickfile").set_input_files({"name":"private.txt","mimeType":"text/plain","buffer":b"synthetic account isolation test"})
                    page.locator(".sw-attachment-row").wait_for()
                    page.evaluate("()=>{window.testOwner='other';testWheel.attachment.reconcile()}")
                    assert not page.locator(".sw-attachment-tray").is_visible()
                    assert "synthetic account isolation test" not in page.evaluate("()=>testWheel.attachment.prepare('safe').text")
                    print("SWRLZ_WHEELY_ATTACHMENT_TEXT_SCOPE_OK",flush=True)
                    # Real Chromium attachment preparation: keep aspect ratio and full-detail opt-in.
                    import struct,zlib
                    def pc(tag,data):return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
                    w0,h0=1536,1024
                    raw=bytes.fromhex("89504e470d0a1a0a")+pc(b"IHDR",struct.pack(">IIBBBBB",w0,h0,8,2,0,0,0))+pc(b"IDAT",zlib.compress((b"\x00"+b"\x80\x60\xe0"*w0)*h0))+pc(b"IEND",b"")
                    page.locator("#swWheelyPickimage").set_input_files({"name":"large.png","mimeType":"image/png","buffer":raw})
                    page.locator(".sw-attachment-thumb").wait_for()
                    sizes=page.evaluate("""async()=>{const result=[];for(const prompt of ['What do you think of this?','Read all the small text in full detail']){const d=testWheel.attachment.prepare(prompt);if(!d.ok)throw Error('draft not ready');const im=await createImageBitmap(await (await fetch(d.images[0].data)).blob());result.push([im.width,im.height]);im.close()}return result}""")
                    assert sizes==[[768,512],[1536,1024]],sizes
                    page.evaluate("()=>testWheel.attachment.clear()")
                    print("SWRLZ_WHEELY_ADAPTIVE_VISION_OK",flush=True)
                page.close()
                print("SWRLZ_WHEELY_VIEWPORT_OK",w,h,flush=True)
            print("SWRLZ_WHEELY_BROWSER_OK",flush=True)
    finally:browser.close()
