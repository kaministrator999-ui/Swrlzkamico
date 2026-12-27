#!/usr/bin/env python3
"""Verify the exact deployed packet UI script with an actual synthetic worker packet."""
import base64
import hashlib
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

def emit_screenshot(tag, data, *, fd=2, timeout=10):
    """Handle partial writes and backpressure on the deployment log pipe."""
    import os
    import select
    import time
    pending=memoryview(tag.encode("ascii")+b" "+base64.b64encode(data)+b"\n")
    deadline=time.monotonic()+timeout
    while pending:
        left=deadline-time.monotonic()
        if left<=0 or not select.select([], [fd], [], left)[1]:
            return False
        try:
            written=os.write(fd,pending[:4096])
        except BlockingIOError:
            continue
        if not written:
            return False
        pending=pending[written:]
    return True


def check_composer(ctx,html):
    # Execute the exact deployed composer handler in an isolated browser
    # fixture with the send callback replaced by a local counter.
    start=html.index("// SWRLZ_DOUBLE_ENTER_V1")
    keydown=html.index('prompt.addEventListener("keydown",e=>{',start)
    end=html.index("\n      });",keydown)+len("\n      });")
    handler=html[start:end]
    page=ctx.new_page()
    try:
        page.set_content('<textarea id="prompt" maxlength="16000"></textarea><script>const prompt=document.getElementById("prompt");const settingsState={general:{enterToSend:true}};window.sent=[];window.imeEvents=[];function uiCamera(label,data){window.imeEvents.push(label);}function commitDraftFromPrompt(){window.sent.push(prompt.value.trim());prompt.value="";}'+handler+'</script>')
        field=page.locator("#prompt")
        field.fill("Composition check")
        field.evaluate("""n=>n.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true,bubbles:true,cancelable:true}))""")
        assert page.evaluate("sent.length")==0
        if "composer-ime-enter-preserved" in handler:
            assert page.evaluate("imeEvents")==["composer-ime-enter-preserved"]
        field.fill("@render a dragon");field.press("End");field.press("Enter")
        assert field.input_value().endswith("\n") and page.evaluate("sent.length")==0
        page.wait_for_timeout(550)
        field.press("Enter")
        assert page.evaluate("sent.length")==0
        field.fill("@render a lantern");field.press("End");field.press("Enter");field.press("Enter")
        assert page.evaluate("sent")==["@render a lantern"]
        field.fill("Line one");field.press("End");field.press("Shift+Enter");field.press("Shift+Enter")
        assert page.evaluate("sent.length")==1 and field.input_value().endswith("\n\n")
        field.press("Control+Enter")
        assert page.evaluate("sent.length")==2
        field.fill("No shortcut");page.evaluate("settingsState.general.enterToSend=false");field.press("End");field.press("Enter");field.press("Enter")
        assert page.evaluate("sent.length")==2 and field.input_value().endswith("\n\n")
        print("SWRLZ_DOUBLE_ENTER_UI_QA_OK",flush=True)
    finally:page.close()

def check_stop_gate(ctx,html):
    import re
    marker="/* SWRLZ_STOP_STATUS_GATE_V2 */"
    assert html.count(marker)==1
    script=html[html.index(marker):].split("</script>",1)[0]
    style=re.search(r'<style id="swrlz-stop-status-gate-style">.*?</style>',html,re.S).group(0)
    ids=re.search(r'const statusId=("[^"]+"),stopId=("[^"]+");',script)
    status_id,stop_id=map(json.loads,ids.groups())
    page=ctx.new_page()
    try:
        page.set_content(style+'<span id="'+status_id+'">IDLE</span><button id="'+stop_id+'">Stop</button><script>'+script+'</script>')
        status=page.locator("#"+status_id);stop=page.locator("#"+stop_id)
        assert stop.is_hidden()
        status.evaluate("n=>n.textContent='WORKING'")
        page.wait_for_timeout(400);assert stop.is_hidden()
        stop.wait_for(state="visible",timeout=4000)
        status.evaluate("n=>n.textContent='IDLE'");stop.wait_for(state="hidden",timeout=1000)
        status.evaluate("n=>n.textContent='QUEUED'");page.wait_for_timeout(250)
        status.evaluate("n=>n.textContent='IDLE'");page.wait_for_timeout(100)
        status.evaluate("n=>n.textContent='RUNNING'");page.wait_for_timeout(250);assert stop.is_hidden()
        stop.wait_for(state="visible",timeout=4000)
        stop.evaluate("n=>n.hidden=true");assert stop.is_hidden(), "Existing native hidden state must remain authoritative"
        print("SWRLZ_STOP_STATUS_GATE_BROWSER_QA_OK",flush=True)
    finally:page.close()

def check_stream(ctx,script):
    """Exercise the shipped feed in isolation, with synthetic Station status snapshots."""
    from native_upload import FEED,render_progress
    previous='''/* NATIVE_RENDER_FEED_V1 */
const renderFeed=()=>{};
/* END_NATIVE_RENDER_FEED */
/* NATIVE_UPLOAD_HOOK */
const message=String(g.text||"").trim()?"Writing the response":"Starting";'''
    upgraded=render_progress(previous)
    assert upgraded.count(FEED)==1 and upgraded.count("§E model activity")==1
    assert render_progress(upgraded)==upgraded
    page=ctx.new_page()
    try:
        page.set_content('<main id="messageList"><article class="station-live-message"><div class="assistant-body"><p><strong>Modeling activity</strong></p><ul><li>Render finished material views</li><li>Front view captured.</li></ul></div></article></main>')
        page.add_script_tag(content=script)
        page.add_script_tag(content="""
          const messageList=document.querySelector('#messageList');
          let activeThreadId='a';
          const stationGeneration={requestId:'job',threadId:'a',status:[]};
        """+FEED+"""
          window.update=(key,value)=>{
            stationGeneration.status.push({phase:'NATIVE_MODEL_'+key,reason:value});
            renderFeed();
          };
          window.clock=Date.now();Date.now=()=>window.clock;
          update('REVISION','Revising the cape from revision 2.');update('DECODING','Authoring geometry program; 1839 characters generated.');
          if(!document.querySelector('.native-now').textContent.includes('1,839 characters'))throw new Error("missing count");
          update('DIFF','Updated both cape panels. 55 parts stayed unchanged.');
          update('MATERIAL_VIEWS','');update('VIEW','Front view captured.');
        """)
        live=page.locator('.native-render-update')
        assert live.count()==1 and '55 parts' in live.inner_text()
        assert live.locator('.done').count()==1
        page.evaluate("update('RENDER','Native renderer is still working; elapsed 12 seconds.')")
        assert live.locator('[role=status]').inner_text()=='Front view captured.'
        detail=live.locator('.native-worker-detail')
        age=live.locator('.native-update-time')
        history=live.locator('.native-updates')
        assert 'elapsed 12 seconds.' in detail.inner_text()
        assert 'cape from revision 2' in live.locator('.native-focus').inner_text()
        assert page.locator('.native-activity:visible').count()==1
        # A silent worker and repeated snapshots must not advance the task,
        # refresh the age, lose the last real receipt, or duplicate history.
        history.locator('summary').click()
        count=history.locator('li').count()
        assert history.locator('li').first.inner_text()=='Front view captured.'
        page.evaluate("""()=>{
          window.clock+=657000;renderFeed();
          stationGeneration.status=stationGeneration.status.slice(-3);renderFeed();
          renderFeed();
        }""")
        assert live.locator('[role=status]').inner_text()=='Waiting for another worker update'
        assert 'Last confirmed · Front view captured.' in live.inner_text()
        assert '10m 57s ago' in age.inner_text() and 'elapsed 12 seconds.' in detail.inner_text()
        assert history.locator('li').count()==count and history.locator('ol').is_visible()
        page.evaluate("update('VIEW','Side view captured.')")
        assert live.locator('.done').count()==2
        assert 'just now' in age.inner_text() and 'elapsed 12 seconds.' in history.locator('li').first.inner_text()
        history.locator('summary').click()
        page.evaluate("""()=>{
          update('REFERENCE_SOURCES','Using image(s) 1, 2. Geometry only from 2. Sampled armor, belt from color pixels.');
          update('REFERENCE_SOURCES','Measured darker and lighter surface tones for belt.');
          update('MEASURED','Fitted reference proportions for shoulders.');
          update('MESH','Checked 60 parts and 135,484 triangles.');
          update('BUILD','');
          renderFeed();
        }""")
        evidence=live.locator('.native-evidence')
        assert '2 images · 2 sampled colors' in evidence.inner_text()
        evidence.locator('summary').click()
        assert evidence.locator('li').count()==3 and 'Geometry only from 2' in evidence.inner_text()
        assert '60 parts · 135,484 triangles' in live.inner_text()
        evidence.locator('summary').click()
        assert live.locator('.done').count()==0
        page.evaluate("""()=>{
          update('RETRY','Checkpoint 3, attempt 2. Review focus · shoulder width. Your directions · keep the cape.');
          update('AUTONOMOUS_CONTINUE','Rendering a candidate for checkpoint 3. Review focus · shoulder width.');
          update('VIEW','Front view captured.');
          update('CANDIDATE_DIFF','Candidate only · Updated the left pauldron.');
          update('VISION_COMPARE','Comparing the proposed render against the retained checkpoint.');
        }""")
        assert all(t in live.inner_text() for t in ('shoulder width','keep the cape','Candidate only','Comparing the proposed'))
        assert live.locator('.done').count()==1
        page.evaluate("update('REGRESSION_REJECTED','Keeping checkpoint 3.')")
        assert not live.locator('.native-mesh').inner_text() and not live.locator('.done').count()
        assert '2 sampled colors' in evidence.inner_text()
        assert 'Candidate only' not in live.inner_text() and 'Keeping checkpoint 3' in detail.inner_text()
        # Numbered receipts can repeat the same text. A replay with an older
        # cursor, or events belonging to another request, cannot replace one.
        page.evaluate("""()=>{
          window.snapshot=(n,text,id='job')=>{
            stationGeneration.lastSeq=n;
            stationGeneration.status=[{requestId:id,seq:n,phase:'NATIVE_MODEL_VISION_REVIEW',reason:text}];
            renderFeed();
          };
          snapshot(60,'Inspecting uploaded reference pixels.');
          window.clock+=28000;snapshot(61,'Inspecting uploaded reference pixels.');
          window.clock+=4000;snapshot(60,'Old data');snapshot(61,'Inspecting uploaded reference pixels.');
          snapshot(62,'Unrelated job','other');
        }""")
        assert 'Reading the reference' in live.inner_text() and '4s ago' in age.inner_text()
        assert 'Old data' not in live.text_content() and 'Unrelated job' not in live.text_content()
        page.evaluate("""()=>{
          for(let n=63;n<=108;n++)snapshot(n,'Review '+n+' <img src=x> '+('x'.repeat(601)));
        }""")
        assert 'Review 108 <img src=x>' in detail.inner_text() and not live.locator('img').count()
        assert history.locator('li').count()==39
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.evaluate("""()=>{
          function addControl(){
            const div=document.createElement("div");
            div.dataset.nativePacket="true";div.dataset.verified="true";
            div.innerHTML='<div data-native-checkpoint-controls data-request="job" data-thread="a" hidden><input></div>';
            messageList.querySelector("article").append(div);renderFeed();
          }
          addControl();messageList.querySelector("input").value="keep this draft";addControl();
        }""")
        controls=page.locator('[data-native-checkpoint-controls]')
        assert controls.first.is_visible() and controls.last.is_hidden()
        page.evaluate('document.querySelector("input").value="";renderFeed()')
        assert controls.first.is_hidden() and controls.last.is_visible()
        page.evaluate("stationGeneration.cancelRequested=true;renderFeed()")
        assert controls.last.is_hidden()
        controls.evaluate_all("nodes=>nodes.forEach(n=>n.parentNode.remove())")
        assert 'Stop requested' in live.inner_text()
        page.evaluate("activeThreadId='b';renderFeed()")
        assert not live.count()
        page.evaluate("activeThreadId='a';stationGeneration.terminal=true;renderFeed()")
        assert not live.count()
        log=page.locator('.native-log')
        toggle=page.locator('.native-activity button')
        toggle.wait_for()
        assert log.is_hidden()
        toggle.click()
        assert log.is_visible()
        page.evaluate("""()=>{const li=document.createElement('li');li.textContent='Rear view captured.';document.querySelector('ul').append(li)}""")
        page.wait_for_function("document.querySelector('.native-activity [role=status]').textContent==='Rear view captured.'")
        assert log.is_visible()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator('.native-activity').count()==1
        # Check the plain-text rendering used by Station's fence parser as well.
        page.evaluate("""source=>{
          const body=document.querySelector('.assistant-body'),span=document.createElement('div');
          span.className='message-text';span.textContent=source;body.replaceChildren(span);
        }""","Working on your model.\n\n**Modeling activity**\n\n- Render finished material views\n- Front view captured.\n- <img src=x>\n\n**Revision 2** · Updated a panel.")
        page.wait_for_function("document.querySelector('.message-text .native-activity .done')")
        assert page.locator('.native-log li').count()==3 and not page.locator('.message-text img').count()
        visible=page.locator('.message-text').inner_text()
        assert all(t in visible for t in ("Working on your model.","Revision 2","Updated a panel."))
        assert "**" not in visible and page.locator('.native-log').is_hidden()
        page.locator('.native-activity button').click()
        assert "<img src=x>" in page.locator('.native-log').inner_text()
        print("SWRLZ_MODEL_STREAM_QA_OK",flush=True)
    finally:page.close()


def check_picker(page):
    """The selected tile and zoom buffer must use the verified JPEG."""
    panel=page.locator("[data-native-packet][data-verified=true]")
    picker=panel.locator("[data-native-view-picker]")
    image=panel.locator("img[data-native-view=material]")
    width,height=image.evaluate("n=>[n.naturalWidth,n.naturalHeight]")
    assert width==768 and height in (664,996)
    keys=["front","side","rear","three"]+(["face","profile"] if height==996 else [])
    assert picker.locator("button").count()==len(keys)+1
    cell="""(frame,n)=>{
      const f=frame.getBoundingClientRect(),img=frame.querySelector('img'),i=img.getBoundingClientRect();
      return f.width>0 && Math.abs(i.width-2*f.width)<.5 && Math.abs(i.height-f.height*img.naturalHeight/332)<1 &&
        Math.abs(f.left-i.left-(n%2)*f.width)<.5 && Math.abs(f.top-i.top-Math.floor(n/2)*f.height)<.5;
    }"""
    for index,key in enumerate(keys):
        picker.locator("[data-native-angle="+key+"]").click(timeout=3000)
        assert picker.locator("[aria-pressed=true]").get_attribute("data-native-angle")==key
        assert panel.locator("[data-native-frame="+key+"]").evaluate(cell,index)
    image.focus();page.keyboard.press("Enter")
    detail=page.locator("[data-native-lightbox] [data-native-frame="+keys[-1]+"]")
    detail.wait_for(timeout=3000)
    assert detail.evaluate(cell,len(keys)-1)
    assert detail.locator("img").get_attribute("src")==image.get_attribute("src")
    page.keyboard.press("+")
    assert "scale(1.2)" in detail.evaluate("frame=>frame.style.transform")
    page.keyboard.press("Escape")
    assert not page.locator("[data-native-lightbox]").count()
    assert image.evaluate("n=>document.activeElement===n")
    picker.locator("[data-native-angle=all]").click()
    print("SWRLZ_NATIVE_VIEW_PICKER_QA_OK",flush=True)


def check_steering(page):
    """Simulate delayed replies and stale receipts without posting a live action."""
    controls=page.locator("[data-native-checkpoint-controls]")
    field=controls.locator("input")
    send=controls.get_by_role("button",name="Queue steering")
    result=controls.locator("[data-native-control-result]")
    assert send.is_disabled()
    page.evaluate("""()=>{
      window.originalFetch=window.fetch;
      window.pending=[];
      window.fetch=(url,options)=>new Promise(resolve=>{
        const data=JSON.parse(options.body);
        window.pending.push(mode=>resolve({ok:mode!=='rejected',json:async()=>mode==='rejected'?
          {ok:false,code:'STEERING_QUEUE_FULL'}:
          {...data,requestId:mode==='stale'?'another':data.requestId,ok:true,steeringQueued:1}}));
      });
    }""")
    def reply(mode):
        page.evaluate("mode=>window.pending.shift()(mode)",mode)
        page.wait_for_function("document.querySelector('[data-native-checkpoint-controls]').getAttribute('aria-busy')==='false'",timeout=2500)
    try:
        field.fill("Increase the cloak clearance")
        field.evaluate("el=>el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',isComposing:true}))")
        assert page.evaluate("pending.length===0")
        field.press("Enter")
        assert send.is_disabled()
        field.fill("Keep the crest")
        reply("sent")
        assert field.input_value()=="Keep the crest" and 'Increase the cloak clearance' in result.inner_text()
        send.click()
        reply("stale")
        assert result.get_attribute("data-state")=="unknown" and field.input_value()=="Keep the crest"
        send.click()
        reply("rejected")
        assert "No control was applied" in result.inner_text() and field.input_value()=="Keep the crest"
        send.click()
        reply("sent")
        assert result.get_attribute("data-state")=="queued" and not field.input_value() and send.is_disabled()
        print("SWRLZ_NATIVE_STEERING_QA_OK",flush=True)
    finally:page.evaluate("()=>{window.fetch=window.originalFetch;}")


def main():
    packet=json.load(sys.stdin)
    # UI-only checkpoint metadata fixture: does not alter hashed model/render
    # source, does not invoke production Station or assume live job ownership.
    packet["checkpoint"]={"number":2,"maxCheckpoints":2,"requestId":"qa-native-control",
                          "threadId":"qa-sandbox-thread","sourceSha256":packet["geometry"]["sha256"]}
    script=Path(sys.argv[1]).read_text()
    assert "SWRLZ_NATIVE_PACKET_UI_V1" in script and "</script" not in script.lower()
    origin="https://native-packet.invalid"
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
            proxy={"server":"http://127.0.0.1:9","bypass":""},
            args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
        ctx=b.new_context(viewport={"width":412,"height":915},accept_downloads=True,service_workers="block")
        def route(r):
            if r.request.url==origin+"/":
                r.fulfill(status=200,content_type="text/html; charset=utf-8",body="<!doctype html><html><head><meta charset='utf-8'></head><body><section class='code-block'><div class='code-head'>Code</div><pre><code></code></pre></section><script>"+script+"</script></body></html>")
            else:r.abort()
        ctx.route("**/*",route)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)[:300]))
        try:
            check_stream(ctx,script)
            page.goto(origin+"/",wait_until="domcontentloaded")
            assert page.evaluate("document.characterSet")=="UTF-8", "Native packet fixture must decode UTF-8"
            page.locator("pre code").evaluate("(n,t)=>n.textContent=t",json.dumps(packet,ensure_ascii=False,separators=(",",":")))
            page.wait_for_function("""()=>{const p=document.querySelector("[data-native-packet]");return p?.dataset.verified==="true"||p?.dataset.verified==="false"||!!document.querySelector("pre code")?.dataset.nativeError}""",timeout=12000)
            assert page.locator("[data-native-packet][data-verified='true']").count()==1, "Native packet verification failed"
            page.wait_for_function("document.querySelector('[data-native-packet] img[data-native-view=material]')?.naturalWidth>0")
            assert packet.get("wireframeJpeg"), "Live worker must supply actual wireframe"
            page.wait_for_function("document.querySelector('[data-native-packet] img[data-native-view=wireframe]')?.naturalWidth>0")
            assert page.locator("[data-native-packet] img").count()==2
            check_picker(page)
            # Every image enlarges from the exact SHA-verified capture.
            page.locator("[data-native-packet] img[data-native-view=material]").click()
            assert page.locator("[data-native-lightbox=true][role=dialog]").count()==1
            stage=page.locator("[data-native-zoom-stage]")
            assert stage.count()==1
            page.keyboard.press("+")
            scale=page.locator("[data-native-lightbox] img").evaluate("(n)=>n.style.transform")
            assert "scale(" in scale and "scale(1)" not in scale
            page.get_by_role("button",name="Close enlarged render").click()
            assert page.locator("[data-native-lightbox]").count()==0
            page.locator("[data-native-packet] img[data-native-view=wireframe]").click()
            assert page.locator("[data-native-lightbox]").count()==1
            page.keyboard.press("Escape")
            assert page.locator("[data-native-lightbox]").count()==0
            assert page.locator("[data-native-checkpoint-controls] button").count()==4
            assert page.locator("[data-native-checkpoint-controls] input[aria-label='Steer the next model revision']").count()==1
            check_steering(page)
            page.get_by_role("button",name="Pause at next checkpoint").click()
            page.wait_for_function("""()=>document.querySelector('[data-native-control-result]')?.dataset.state==='unknown'""")
            assert page.locator("[data-native-packet][data-verified='true']").count()==1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download(timeout=15000) as wire_event:
                page.get_by_role("button",name="Save wireframe").click()
            assert hashlib.sha256(Path(wire_event.value.path()).read_bytes()).hexdigest()==packet["wireframeSha256"]
            with page.expect_download(timeout=15000) as event:
                page.get_by_role("button",name="Download editable §E JSON").click()
            file=Path(event.value.path())
            assert hashlib.sha256(file.read_bytes()).hexdigest()==packet["geometry"]["sha256"]
            assert json.loads(file.read_text())["schema"]=="swyrl-model-atelier-v1"
            assert page.locator("pre").is_hidden()
            print("SWRLZ_NATIVE_PACKET_UI_QA_OK",flush=True)
            if len(sys.argv)>2:
                deployed=Path(sys.argv[2]).read_text()
                check_composer(ctx,deployed)
                check_stop_gate(ctx,deployed)
            screen=page.screenshot(type="jpeg",quality=60,timeout=5000,full_page=True)
            if len(screen)<120000:emit_screenshot("SWRLZ_NATIVE_PACKET_UI_QA_JPEG",screen)
        except Exception:
            try:
                state=page.evaluate("""()=>({encoding:document.characterSet,secure:isSecureContext,subtle:!!globalThis.crypto?.subtle,decompress:typeof DecompressionStream,card:document.querySelector('[data-native-packet]')?.dataset.verified||null,reason:document.querySelector('[data-native-packet] small')?.textContent||null,scanError:document.querySelector('pre code')?.dataset.nativeError||null,packetLength:document.querySelector('pre code')?.textContent.length||0})""")
                print("SWRLZ_NATIVE_PACKET_UI_FAILURE "+json.dumps({"state":state,"pageErrors":errors[:5]}),file=sys.stderr,flush=True)
                data=page.screenshot(type="jpeg",quality=50,timeout=5000)
                if len(data)<120000:emit_screenshot("SWRLZ_NATIVE_PACKET_UI_FAILURE_JPEG",data)
            except Exception as exc:
                print("SWRLZ_NATIVE_PACKET_UI_DIAGNOSTIC_FAILED "+type(exc).__name__,file=sys.stderr,flush=True)
            raise
        finally:
            ctx.close();b.close()
if __name__=="__main__":main()
