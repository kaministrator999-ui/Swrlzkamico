"""Exercise the served composer, owner session and actual local WebGL preview."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def open_checkpoint(page,data,jpeg):
    """Render a local checkpoint fixture through the served card and viewer."""
    import base64,gzip,hashlib
    doc=json.loads(data)
    packet=dict(schema="swrlz-native-production-packet-v1",renderer="§E",family="authored",
        modelEncoding="gzip+base64",modelGzip=base64.b64encode(gzip.compress(data,1)).decode(),
        geometry=dict(parts=len(doc["parts"]),triangles=sum(len(p["topologyMesh"]["indices"])//3 for p in doc["parts"]),
                      sha256=hashlib.sha256(data).hexdigest()),
        previewJpeg=jpeg,previewSha256=hashlib.sha256(base64.b64decode(jpeg)).hexdigest(),
        viewReceipts=[{}]*4,checkpoint=dict(number=1,maxCheckpoints=2))
    page.evaluate("""s=>{
        const host=document.createElement('section');
        host.id='viewport-test';
        host.style.cssText='position:fixed;inset:0;overflow:auto;z-index:2147483647;background:#121526;color:white';
        host.innerHTML='<pre><code></code></pre>';
        host.querySelector('code').textContent=s;document.body.append(host);
    }""",json.dumps(packet))
    host=page.locator("#viewport-test")
    host.get_by_text("Open 3D view",exact=True).click()
    canvas=host.locator("canvas")
    canvas.wait_for()
    return host


def check_viewport(page,data,jpeg):
    host=open_checkpoint(page,data,jpeg)
    canvas=host.locator("canvas")
    start=canvas.evaluate("c=>c.toDataURL()")
    host.get_by_text("+",exact=True).click()
    assert canvas.evaluate("c=>c.toDataURL()")!=start
    host.get_by_text("Reset",exact=True).click()
    assert canvas.evaluate("c=>c.toDataURL()")==start
    canvas.scroll_into_view_if_needed()
    box=canvas.bounding_box()
    session=page.context.new_cdp_session(page)
    for kind,d in [("touchStart",32),("touchMove",65),("touchEnd",0)]:
        points=[dict(x=box["x"]+box["width"]/2+sign*d,y=box["y"]+box["height"]/2,id=i)
                for i,sign in enumerate((-1,1))] if d else []
        session.send("Input.dispatchTouchEvent",dict(type=kind,touchPoints=points))
    page.wait_for_function("s=>document.querySelector('#viewport-test canvas').toDataURL()!==s",arg=start)
    session.detach()
    host.get_by_text("Reset",exact=True).click()
    canvas.hover()
    page.mouse.down()
    box=canvas.bounding_box()
    page.mouse.move(box["x"]+box["width"]*.8,box["y"]+box["height"]*.4)
    page.mouse.up()
    assert canvas.evaluate("c=>c.toDataURL()")!=start
    host.get_by_text("Close 3D view",exact=True).click()
    assert canvas.count()==0
    host.evaluate("n=>n.remove()")
    print('SWRLZ_NATIVE_WORKER_TRACE {"case":"checkpoint-viewport","zoom":true,"rotate":true}',flush=True)


def check_reading(browser):
    # Exercise shipped interaction code without sending or cancelling a real job.
    from native_upload import READING,STOP
    page=browser.new_page(viewport={"width":393,"height":740})
    try:
        page.set_content('<button id="stopButton">Stop</button><div id="chatViewport" style="overflow:auto;height:300px"><div id="body"></div></div>')
        page.evaluate("""()=>{
          const chatViewport=document.querySelector('#chatViewport'),stopButton=document.querySelector('#stopButton');
          let activeThreadId="a",followLatest=true,jumpLatest={},stationGeneration={requestId:"qa",threadId:"a"};
          const scheduleStationSync=()=>{},renderAssistantContent=(n,t)=>n.textContent=t;
          let sent=[];
          const fetch=async(path,opts)=>{sent.push([path,JSON.parse(opts.body).requestId]);return {ok:true,json:async()=>({ok:true,requestId:'qa',state:'CANCEL_REQUESTED'})}};
        """+READING+STOP+r"""
          const body=document.querySelector('#body');
          const first="\x60\x60\x60swrlz-native-packet\n{}\n\x60\x60\x60\n";
          checkpointBody(body,first,"qa");
          const keep=body.firstChild;
          keep.style.height="1000px";
          chatViewport.scrollTop=240;
          chatViewport.dispatchEvent(new WheelEvent('wheel',{deltaY:-90}));
          checkpointBody(body,first+"More progress","qa");
          if(!reading()||followLatest||keep!==body.firstChild||chatViewport.scrollTop!==240)throw Error('Reading position changed');
          releaseReading();
          if(reading())throw Error('Jump blocked');
          stopButton.click();
          if(sent.length!==1||sent[0][0]!=="/api/lalm_station/cancel"||sent[0][1]!=="qa")throw Error('Stop request mismatch');
          window.confirmed=()=>stationGeneration.cancelRequested;
        }""")
        page.wait_for_function("window.confirmed()",timeout=3000)
    finally:page.close()


def check_local_revisions(browser):
    """Exercise composer, immutable IndexedDB edits and the real WebGL view offline."""
    import os,base64
    root=Path(__file__).parent
    page=browser.new_page(viewport={"width":390,"height":844},has_touch=True)
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.set_default_timeout(10000)
    page.route("**/*",lambda r:r.fulfill(body="""<!doctype html><style>
       body{color:#f1efff;background:#15152a;font:16px system-ui}
       </style><main id="messageList"></main><textarea id="prompt"></textarea><button id="sendButton">Send</button>""",
       content_type="text/html") if r.request.resource_type=="document" else r.abort())
    page.goto("http://127.0.0.1/offline")
    page.add_script_tag(path=str(root/"native_upload.js"))
    page.add_script_tag(path=str(root/"native_packet_ui_v1.js"))
    page.add_script_tag(type="module",content=
        "import * as T from 'data:text/javascript;base64,"+base64.b64encode(
          (root/"native_three_vendor.mjs").read_bytes()).decode()+"';window.swrlzUpload.ready(T)")
    page.evaluate(r"""()=>{
      window.current={id:"local-qa",messages:[]};
      window.swrlzModelThread=()=>current.id;
      const field=document.querySelector("#prompt");
      window.sendLocal=async text=>{
        field.value=text;
        const send=swrlzUpload.prepare(field,current,false);
        if(!send)return null;
        const key=await send(current.id);
        field.value="";
        current.messages.push({role:"assistant",text:"\nswrlz-local-model:"+key+"\n"});
        return key;
      };
      window.readLocal=async key=>{
        const db=await new Promise(ok=>indexedDB.open("swrlz-native-files-v1").onsuccess=e=>ok(e.target.result));
        const read=k=>new Promise(ok=>db.transaction("models").objectStore("models").get([current.id,k]).onsuccess=e=>ok(e.target.result));
        const entry=await read(key);
        const doc=entry.source?await read(entry.source):entry;
        db.close();
        return JSON.parse(await (doc.file||doc).text());
      };
      document.querySelector("#sendButton").onclick=async()=>window.original=await sendLocal(field.value);
    }""")
    schema="swyrl-model-atelier-v1"
    doc=dict(schema=schema,parts=[dict(id="bracer-"+side,position=[x,0,0],color=color,
         topologyMesh=dict(positions=[-.35,-.5,0,.35,-.5,0,0,.5,0],indices=[0,1,2]))
         for side,x,color in [("left",-.45,"#9edaff"),("right",.45,"#bda2f0")]])
    source=dict(schema=schema,model=doc)
    page.locator("#nativeUploadPicker").set_input_files(dict(name="armour.json",mimeType="application/json",buffer=json.dumps(source).encode()))
    page.wait_for_function("window.original")
    send=lambda text:page.evaluate("s=>sendLocal(s)",text)
    read=lambda key:page.evaluate("k=>readLocal(k)",key)
    def rejects(text,reason):
        err=page.evaluate("async s=>{try{await sendLocal(s)}catch(e){return e.message}}",text)
        assert err and reason in err,(text,err)
    original=page.evaluate("original")
    rejects("move it up by 0.02","Name a part")
    rejects("move the bracer up by 0.02","Choose left")
    first=send("move the left bracer up by 0.02")
    materials=page.evaluate("""async model=>{
      const parts=["matte","silk","metal","gloss",{roughness:0,metalness:0}].map(material=>({...model.parts[0],material}));
      return (await swrlzUpload.inspect(new File([JSON.stringify({...model,parts})],"test.json")))
        .parts.map(p=>[p.material.roughness,p.material.metalness]);
    }""",doc)
    assert materials==[[.85,.05],[.53,.05],[.28,.68],[.19,.05],[0,0]]
    assert read(first)["model"]["parts"][0]["position"]==[-.45,.02,0]
    second=send("Now rotate it around y by -10 degrees")
    assert abs(read(second)["model"]["parts"][0]["rotation"][1]+.174532925)<1e-7
    assert read(second)["model"]["parts"][1]==doc["parts"][1]
    assert read(send("undo"))==read(first)
    assert read(send("undo the last edit"))==source
    rejects("undo","first local version")
    assert read(send("redo"))==read(first)
    assert read(send("redo that"))==read(second)
    assert read(send("undo"))==read(first)
    third=send("scale it by 110%")
    assert read(third)["model"]["parts"][0]["scale"]==[1.1]*3
    rejects("redo","no edit to redo")
    assert read(original)==source and read(second)["model"]["parts"][0].get("scale") is None
    assert send("render it again")==third
    for question in ("show me the changes","Could you show how this works?", "move on to the cape","raise the resolution"):
        assert send(question) is None,question
    page.evaluate('current.messages.push({role:"assistant",text:"An unrelated answer."})')
    assert send("move it left") is None and send("undo") is None
    page.evaluate("current.messages.pop()")
    assert page.evaluate("""()=>{
       const part={semantic:{component:"bracer",side:"bilateral"}};
       try{swrlzUpload.resolveComponent({parts:[part]},"left bracer")}catch(e){return /shared/.test(e.message)}
    }""")
    page.evaluate("""key=>{
       document.querySelector("#messageList").innerHTML='<div class="assistant-body"><pre><code>swrlz-local-model:'+key+'</code></pre></div>';
       window.current.messages.push({role:"assistant",text:"swrlz-native-production-packet-v1"});
    }""",third)
    assert send("move it left") is None
    page.locator("canvas").wait_for()
    page.get_by_text("Scaled left bracer to 110%",exact=False).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if os.environ.get("SWRLZ_LOCAL_QA_IMAGE"):
        page.locator(".swrlz-native-packet-card").screenshot(path=os.environ["SWRLZ_LOCAL_QA_IMAGE"])
    jpeg=page.evaluate("document.createElement('canvas').toDataURL('image/jpeg').split(',')[1]")
    host=open_checkpoint(page,json.dumps(doc).encode(),jpeg)
    copy=host.get_by_text("Edit local copy",exact=True)
    field=page.locator("#prompt")
    field.fill("Keep this draft")
    copy.click()
    assert field.input_value()=="Keep this draft"
    field.fill("")
    copy.click()
    assert field.input_value()=="@render"
    host.evaluate("n=>n.remove()")
    page.get_by_text("Cancel",exact=True).click()
    assert field.input_value()==""
    host=open_checkpoint(page,json.dumps(doc).encode(),jpeg)
    host.get_by_text("Edit local copy",exact=True).click()
    local=send("@render")
    assert read(local)==doc
    assert read(send("hide the right bracer"))["parts"][1]["visible"] is False
    assert read(send("undo"))==doc and read(local)==doc
    assert not errors,errors
    page.close()
    print("SWRLZ_LOCAL_MODEL_REVISIONS_OK",flush=True)

def verify():
    url="http://127.0.0.1:8766/chat/%C2%A7wyrlz/"
    # White base color ensures the red pixel assertion fails if JPEG decoding falls back.
    atlas="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAEAAQDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAX/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAABgf/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCEAKqw/9k="
    doc={"schema":"swyrl-model-atelier-v1","parts":[{"topologyMesh":{
        "positions":[-1,-1,0,1,-1,0,0,1,0],"indices":[0,1,2],"uvs":[0,0,1,0,.5,1]},"color":"#ffffff","uvPaintPNG":atlas}]}
    data=json.dumps(doc).encode()+b" "*300000
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",chromium_sandbox=True,
            args=["--disable-dev-shm-usage","--enable-unsafe-swiftshader","--disable-background-networking"])
        if "--local-revisions" in sys.argv:
            check_local_revisions(browser)
            browser.close()
            return
        if "--render-feed" in sys.argv:
            verify_render(browser)
            browser.close()
            return
        page=browser.new_page(viewport={"width":412,"height":915},has_touch=True,service_workers="block")
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1:8766/") else r.abort())
        page.set_default_timeout(15000)
        page.goto(url,wait_until="domcontentloaded")
        page.wait_for_function("window.swrlzUpload && !document.querySelector('#prompt').disabled")
        page.wait_for_timeout(800)
        picker=page.locator("#nativeUploadPicker")
        card=page.locator(".swrlz-native-packet-card canvas")
        with page.expect_response(lambda r:r.url.endswith("/api/lalm_station/send")) as first:
            picker.set_input_files({"name":"triangle.json","mimeType":"application/json","buffer":data})
        assert first.value.ok
        payload=first.value.request.post_data_json
        assert payload["nativeUpload"] and "projectFiles" not in payload and len(first.value.request.post_data)<100000
        card.first.wait_for()
        # Station can replace the card on sync. Sample the current connected
        # preview until it actually contains the JPEG color, in both renders.
        def verify_texture(index):
            page.wait_for_function("""i=>{
              const c=document.querySelectorAll('.swrlz-native-packet-card canvas')[i];
              if(!c || !c.isConnected)return false;
              const p=document.createElement('canvas').getContext('2d');
              p.drawImage(c,-400,-400);
              const [r,g,b]=p.getImageData(0,0,1,1).data;
              return r>b+20
            }""",arg=index,polling=150,timeout=12000)
        verify_texture(0)
        page.fill("#prompt","Render it again")
        with page.expect_response(lambda r:r.url.endswith("/api/lalm_station/send")) as second:
            page.click("#sendButton")
        assert second.value.ok and second.value.request.post_data_json["nativeUpload"]==payload["nativeUpload"]
        card.nth(1).wait_for()
        verify_texture(1)
        check_reading(browser)
        check_viewport(page,data,atlas.split(",")[1])
        card.last.screenshot(path=str(Path.cwd()/"native-upload-qa.png"))
        browser.close()
        print('SWRLZ_NATIVE_WORKER_TRACE {"case":"uploaded-json-chromium","views":2}',flush=True)



def verify_render(browser):
    import time
    from native_packet_ui_qa import emit_screenshot
    # Fresh guest session with no prior models, account or uploaded files.
    page=browser.new_page(viewport={"width":412,"height":915},service_workers="block")
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1:8766/") else r.abort())
    page.goto("http://127.0.0.1:8766/chat/%C2%A7wyrlz/",wait_until="domcontentloaded")
    page.wait_for_function("window.swrlzUpload && !document.querySelector('#prompt').disabled")
    page.wait_for_timeout(900)
    page.fill("#prompt","@render Create an original female assassin named Aelith with a slender athletic physique, silver ponytail, black and violet fitted armor, gold detailing, luminous cyan eyes and a sword. Inspect and improve her proportions and geometry.")
    start=time.monotonic()
    with page.expect_response(lambda r:r.url.endswith("/api/lalm_station/send")) as send:
        page.click("#sendButton")
    assert send.value.ok
    body=send.value.request.post_data_json
    control={k:body[k] for k in ("requestId","threadId")}
    control["mode"]="stop_next"
    assert page.evaluate("""async body=>(await fetch('/api/lalm_station/native-model-control',
        {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})).ok""",control)
    def receipt(stage):
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(dict(case="mobile-aelith",stage=stage,seconds=round(time.monotonic()-start,2))),flush=True)
    page.locator(".native-render-update").first.wait_for(timeout=12000)
    receipt("visible")
    page.wait_for_function("""()=>/building|generating|rendering|inspecting|captur|preparing|opening|textures|receiv.*review/i.test(document.querySelector('.native-render-update')?.textContent||'')""",timeout=100000)
    receipt("worker-progress")
    def screenshot(stage):
        data=page.screenshot(type="jpeg",quality=63)
        if len(data)>=90000 or not emit_screenshot("SWRLZ_NATIVE_WORKER_QA_JPEG",data):
            receipt(stage+"-screenshot-unavailable")
    page.locator(".native-render-update").first.scroll_into_view_if_needed()
    screenshot("progress")
    card=page.locator('.swrlz-native-packet-card[data-verified="true"]').first
    card.wait_for(timeout=390000)
    receipt("verified-card")
    card.locator("img").last.scroll_into_view_if_needed()
    screenshot("result")
    page.close()

if __name__=="__main__":
    verify()
