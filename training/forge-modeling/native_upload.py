"""Install the device-local model viewer in the existing Station turn lifecycle."""
import re


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError("Native upload hook drift " + old[:44])
    return src.replace(old, new)


def stop_support(src):
    marker="# NATIVE_STATION_STOP_V2"
    if marker in src:return src
    def hook(line,code):
        nonlocal src
        matches=list(re.finditer(r"^( *)"+re.escape(line)+r"[ \t]*$",src,re.M))
        if len(matches)!=1:raise ValueError("Station stop hook drift "+line[:40])
        m=matches[0]
        src=src[:m.start()]+"\n".join(m[1]+row for row in code.splitlines())+src[m.end():]
    loop="for event in event_source:"
    hook(loop,marker+'''
from native_job_controls_v1 import station_events,retained_text
_station_events=station_events(event_source,s,request_id)
for event in _station_events:''')
    hook('if cancelled:', '''if cancelled:
    _station_events.close()
    # Persist only fully delimited native models through normal owner storage.
    # Discard an unfinished next packet and its incomplete code fence.
    _retained=retained_text(text) if "swrlz-native-packet" in text else ""
    if _retained:
        with _lock:
            g=s.get("activeGeneration")
            if not g or g.get("requestId")!=request_id:return
            text=g["text"]=_retained
            completed=True
            g["status"].append({"phase":"NATIVE_MODEL_STOPPED","reason":"Stopped by user. Saving the last complete model."})
    else:''')
    start=src.index('    else:',src.index('reason":"Stopped by user. Saving'))+len('    else:\n')
    end=src.index('if not text:raise RuntimeError("R39 emitted no DELTA")',start)
    end=src.rfind("\n",start,end)+1
    src=src[:start]+"".join("    "+row for row in src[start:end].splitlines(True))+src[end:]
    cancel='g["cancelRequested"]=True;g["status"].append({"phase":"CANCEL_REQUESTED","reason":"User requested stop"})'
    hook(cancel,'''if g.get("phase")=="PERSISTING":return {"ok":True,"requestId":rid,"state":"PERSISTING"}
if not g.get("cancelRequested"):
    '''+cancel+'''
from native_job_controls_v1 import interrupt_native
interrupt_native(g)''')
    hook('state="CANDIDATE_REJECTED" if rejected else "COMPLETE"', 'state="CANCELLED" if cancelled else "CANDIDATE_REJECTED" if rejected else "COMPLETE"')
    hook('g.update(terminal=True,phase="COMPLETE")', 'g.update(terminal=True,phase="CANCELLED" if cancelled else "COMPLETE")\nif cancelled:g["terminalType"]="CANCELLED"')
    compile(src,"station.py","exec")
    return src


def station(src):
    src=stop_support(src)
    if "# NATIVE_UPLOAD_V1" in src:
        return src
    anchor = "    vision_images=None"
    src = once(src, anchor, r'''    # NATIVE_UPLOAD_V1
    import re as _upload_re
    _upload=body.pop("nativeUpload",None)
    if _upload is not None and (not isinstance(_upload,str) or
            not _upload_re.fullmatch("[a-f0-9]{32}",_upload) or
            any(body.get(k) for k in ("visionImages","projectFiles","githubAction","githubStart"))):
        raise HTTPException(400,"Invalid model attachment")
''' + anchor)
    anchor = "    if vision_images:\n        # Native Station turn already committed."
    src = once(src, anchor, '''    if _upload:
        payload["_device_model"]=_upload
    if vision_images or _upload:
        # Native Station turn already committed.''')
    src = once(src, '        payload["visionImages"]=vision_images',
               '        if vision_images:payload["visionImages"]=vision_images')
    src = once(src, 's["activeGeneration"]["selectedModelId"]="qwen3-vl-4b"',
               's["activeGeneration"]["selectedModelId"]="local-model" if _upload else "qwen3-vl-4b"')
    src = once(src, '"modelId":"qwen3-vl-4b"', '"modelId":"local-model" if _upload else "qwen3-vl-4b"')
    anchor = '        if payload.get("visionImages"):'
    src = once(src, anchor, r'''        if payload.get("_device_model"):
            card="Model preview on the uploading device.\n\n```text\nswrlz-local-model:"+payload["_device_model"]+"\n```"
            event_source=iter([{"type":"DELTA","text":card},{"type":"COMPLETE"}])
        elif payload.get("visionImages"):''')
    compile(src,"station.py","exec")
    return src


def ui(src, root):
    if "/* NATIVE_UPLOAD_HOOK */" not in src:
        match = re.search(r'(?:const\s+commitDraftFromPrompt\s*=\s*async\s*\(\s*\)\s*=>|async function commitDraftFromPrompt\(\))\s*\{',src)
        if not match:
            raise ValueError("Missing composer")
        src = once(src,match[0],"/* NATIVE_UPLOAD_HOOK */\nwindow.swrlzModelThread=()=>activeThreadId;\n"+match[0]+'''
        const deviceModel=window.swrlzUpload.prepare(prompt,currentThread(),
          typeof selectedImage!=="undefined"&&!!selectedImage ||
          typeof selectedProjectFiles!=="undefined"&&!!selectedProjectFiles.length);
        if(deviceModel===false)return false;''')
        anchor='messageId:userMessageId,assistantMessageId,'
        src=once(src,anchor,anchor+'...(deviceModel?{nativeUpload:await deviceModel(activeThreadId)}:{}),')
    src=interaction(render_progress(src))
    start='<!-- native-upload-start -->'
    end='<!-- native-upload-end -->'
    if start in src:
        src=src[:src.index(start)]+src[src.index(end)+len(end):]
    vendor=(root/"native_three_vendor.mjs").read_text()
    js=(root/"native_upload.js").read_text()
    if "</script" in (vendor+js).lower():
        raise ValueError("Invalid module boundary")
    # Package the existing pinned Three build without any additional network requests.
    module=vendor.rsplit("export{",1)
    if len(module)!=2:raise ValueError("Three export drift")
    exports=module[1].split("}",1)[0].split(",")
    names={x.strip().split(" as ")[-1]:x.strip().split(" as ")[0] for x in exports}
    bindings=",".join(k+":"+names[k] for k in re.findall(r"\bT\.(\w+)",js) if k in names)
    snippet=start+'<script>'+js+'</script><script type="module">'+vendor+'\nwindow.swrlzUpload.ready({'+bindings+'});</script>'+end
    return once(src,"</body>",snippet+"</body>")


FEED=r'''/* NATIVE_RENDER_FEED_V1 */
const renderFeed=(()=>{

  // Status comes from this generation only. The timer reports how long the
  // client has observed it, never an invented completion percentage.
  const stages={
    EXPLICIT_RENDER:"Reading the request", ROUTE:"Starting an editable model",
    REVISION:"Loading the previous model", RESUME:"Restoring the last checkpoint",
    STEERING:"Applying your queued direction", REFERENCE_ANALYSIS:"Inspecting your reference",
    REFERENCE_KNOWLEDGE:"Checking proportions against the model library",
    REFERENCE_VIEWS:"Checking the reference views", INFERENCE:"Planning the edit",
    DESIGN:"Planning proportions and materials", DIRECT:"Building the character mesh",
    DESIGN_OK:"Component layout ready", LOADING:"Connecting to the modeling service",
    PREFILL:"Preparing the construction plan", DECODING:"Writing the geometry program",
    CONSTRUCTION:"Building the mesh", PAINTING:"Preparing UV textures",
    MATERIALS:"UV textures ready", PROGRAM_OK:"Validated the editable JSON",
    MEMORY_WAIT:"Checking available render memory", MEMORY_RETRY:"Waiting to retry the saved model",
    MEMORY_SERIALIZE:"Preparing memory for rendering", BUILD:"Opening the §E renderer",
    RENDER:"Rendering the wireframe", EDITOR_LOCAL_ENTRY:"Rendering the wireframe in §E",
    WIREFRAME_READY:"Wireframe captured", TEXTURE_UPLOAD:"Loading the material maps",
    MATERIAL_VIEWS:"Rendering the material views", VISION_ADMISSION:"Waiting for visual review",
    VISION_REVIEW:"Inspecting the rendered views", VISION_RESULT:"Visual review received",
    VISION_REPAIR:"Preparing a correction", REPAIR:"Repairing the candidate mesh",
    CANDIDATE_REJECTED:"Checking a failed geometry validation", CORRECTED_RENDER:"Checking the revised render",
    BUSY:"Waiting for the renderer", RENDER_REJECTED:"Checking a render failure",
    VISION_REPAIR_SKIPPED:"Keeping the last verified draft", REFINEMENT_PENDING:"Further refinements recorded",
    CHECKPOINT:"Returning the saved checkpoint", AUTONOMOUS_CONTINUE:"Rendering a proposed correction",
    VISION_COMPARE:"Comparing the revision with the last checkpoint", FIT:"Adjusting connected parts",
    REGRESSION_REJECTED:"Keeping the stronger checkpoint", VISION_UNAVAILABLE:"Visual review unavailable",
    RETRY_WAIT:"Waiting for the next attempt", READY:"Verified the JSON and views",
    QUALITY_ACCEPTED:"Visual review passed", STOPPED:"Stopped at a checkpoint",
    PAUSED:"Paused at a checkpoint", FAILED:"The model could not be completed"
  };
  const angles=["Front","Side","Rear","Three-quarter"];
  const element=(tag,cls,t="")=>{
    const node=document.createElement(tag);node.className=cls;node.textContent=t;return node;
  };
  function makePanel(row){
    const box=element("section","native-render-update native-activity");
    const bar=element("div","native-activity-bar");
    const title=element("strong","","Modeling in §E"),timer=element("span","native-elapsed");
    const status=element("div","native-now"),info=element("div","native-activity-meta");
    const views=element("div","native-activity-views"),wait=element("div","native-activity-meta");
    status.setAttribute("role","status");status.setAttribute("aria-atomic","true");
    timer.setAttribute("aria-label","Time observed in this chat");
    bar.append(title,timer);box.append(bar,status,info,views,wait);
    row.append(box);
    return {box,title,timer,status,info,views,wait};
  }
  const put=(node,text)=>{if(node.textContent!==text)node.textContent=text};
  let session;
  function show(){
    const g=stationGeneration,row=messageList.querySelector(".station-live-message");
    if(!row||!g||g.threadId!==activeThreadId||g.terminal){
      session?.ui?.box.remove();
      if(row)for(const node of row.querySelectorAll("[data-native-checkpoint-controls]"))node.hidden=true;
      session=null;return;
    }
    if(session?.id!==g.requestId||session?.thread!==g.threadId){
      session?.ui?.box.remove();session=null;
    }
    const events=(Array.isArray(g.status)?g.status:[]).filter(e=>typeof e?.phase==="string"&&e.phase.startsWith("NATIVE_MODEL_"));
    if(!events.length)return;
    // Checkpoint controls are useful only on the live request, and only
    // once its packet has verified. Historical copies remain downloadable.
    row.dataset.nativeRequest=g.requestId;
    row.dataset.nativeThread=g.threadId;
    for(const node of row.querySelectorAll("[data-native-checkpoint-controls]")){
      node.hidden=node.dataset.request!==g.requestId||node.dataset.thread!==g.threadId;
    }
    const now=Date.now();
    if(!session)session={id:g.requestId,thread:g.threadId,start:now,last:now};
    if(session.ui?.box.parentElement!==row)session.ui=makePanel(row);
    const ui=session.ui;
    // A status snapshot may contain only a suffix. Accumulate view receipts
    // for this pass and clear them on the next actual capture start.
    for(const item of events){
      const key=item.phase.slice("NATIVE_MODEL_".length),reason=String(item.reason||"").slice(0,220);
      if(key==="BUILD"||key==="MATERIAL_VIEWS")session.angles=new Set();
      if(key==="VIEW"){
        const label=angles.find(v=>reason===v+" view captured.");
        if(label)(session.angles??=new Set()).add(label);
      }
      if(key==="REVISION"||key==="RESUME")session.editing=true;
      if(key==="DIFF"||key==="MEASURED"||key==="MESH")session.info=reason;
      if(key==="VARIANT")session.seed=reason;
      if(key==="RENDER"&&reason.includes("elapsed "))continue;
      const generated=key==="DECODING"&&reason.match(/(\d{1,7}) characters generated\./);
      if(generated)session.note="Writing the geometry program · "+Number(generated[1]).toLocaleString("en-US")+" characters";
      else if(["MESH","MEASURED","DIFF","VIEW","RETRY","REFERENCE_VIEWS"].includes(key))session.note=reason;
      else if(key==="VISION_REVIEW"&&reason.includes("uploaded reference"))session.note="Reading the visible landmarks";
      else if(stages[key])session.note=stages[key];
    }
    const last=events.at(-1);
    const stamp=last.phase+"|"+last.reason+"|"+(last.seq||"");
    if(stamp!==session.stamp){session.stamp=stamp;session.last=now}
    const elapsed=Math.max(0,Math.floor((now-session.start)/1000));
    const age=Math.floor((now-session.last)/1000);
    put(ui.timer,Math.floor(elapsed/60)+":"+String(elapsed%60).padStart(2,"0"));
    put(ui.title,session.editing?"Revising in §E":"Modeling in §E");
    const note=g.cancelRequested?"Stop requested. Waiting for confirmation…":session.note||"Preparing the model";
    put(ui.status,note);
    put(ui.info,session.info&&session.info!==note?session.info:session.seed||"");
    put(ui.wait,age>=25?"Last worker update "+age+" seconds ago.":"");
    const signature=Array.from(session.angles||[]).join("/");
    if(signature!==ui.signature){
      ui.signature=signature;
      ui.views.replaceChildren();
      if(signature)for(const v of angles){
        const done=session.angles.has(v);
        ui.views.append(element("span",done?"done":"",(done?"✓ ":"")+v));
      }
    }
  }
  setInterval(show,1000);
  return show;
})();
/* END_NATIVE_RENDER_FEED */
'''

READING=r'''
      // NATIVE_READING_V2
      let readingThread=null,scrollEpoch=0,lastTouch=0;
      function holdReading(){
        readingThread=activeThreadId;scrollEpoch++;followLatest=false;
        jumpLatest.hidden=false;
      }
      function releaseReading(){readingThread=null;scrollEpoch++}
      const reading=()=>readingThread!==null&&readingThread===activeThreadId;
      chatViewport.addEventListener("wheel",e=>{
        if(e.target.closest("canvas,pre"))return;
        if(e.deltaY<0)holdReading();
        else if(e.deltaY>0&&distanceFromLatest()<4)releaseReading();
      },{passive:true});
      chatViewport.addEventListener("touchstart",e=>{
        lastTouch=e.touches[0]?.clientY||0;
        if(e.target.closest("[data-native-packet]"))holdReading();
      },{passive:true});
      chatViewport.addEventListener("touchmove",e=>{
        if(e.touches.length!==1||e.target.closest("canvas"))return;
        const y=e.touches[0].clientY;
        if(y>lastTouch+1)holdReading();
        else if(y<lastTouch-1&&distanceFromLatest()<4)releaseReading();
        lastTouch=y;
      },{passive:true});
      chatViewport.addEventListener("pointerdown",e=>{
        if(e.target.closest("[data-native-packet]"))holdReading();
      },{passive:true});
      document.addEventListener("keydown",e=>{
        if(e.target.closest("input,textarea,[contenteditable]"))return;
        if(["PageUp","Home","ArrowUp"].includes(e.key))holdReading();
        if(e.key==="End")releaseReading();
      });
      // Render completed checkpoint segments once. Keep canvas, focus and
      // control state attached while the worker streams the next revision.
      function checkpointBody(body,text,key){
        const start="\x60\x60\x60swrlz-native-packet",end="\n\x60\x60\x60\n";
        let state=body._checkpointState;
        if(!state||state.key!==key||!text.startsWith(state.prefix)){
          body.replaceChildren();
          state=body._checkpointState={key,prefix:"",count:0,tail:null};
        }
        let at=state.prefix.length;
        while(true){
          const open=text.indexOf(start,at);
          const close=open<0?-1:text.indexOf(end,open+start.length);
          if(close<0){
            const suffix=text.slice(at,open<0?text.length:open);
            if(suffix!==state.suffix){
              if(!state.tail){state.tail=document.createElement("div");body.append(state.tail)}
              renderAssistantContent(state.tail,suffix,key+"-tail-"+state.count,"");
              state.suffix=suffix;
            }
            return;
          }
          const next=close+end.length;
          const section=document.createElement("div");
          renderAssistantContent(section,text.slice(at,next),key+"-checkpoint-"+state.count++,"");
          state.tail?.remove();state.tail=null;state.suffix="";
          body.append(section);
          at=next;state.prefix=text.slice(0,next);
        }
      }
'''

STOP=r'''
      const stopNotice=document.createElement("small");
      stopNotice.setAttribute("role","status");
      stopNotice.style.cssText="position:fixed;bottom:110px;left:5%;max-width:90%;background:#102337;color:#effaff;border-radius:10px;padding:9px;z-index:10000;pointer-events:none";
      stopNotice.hidden=true;document.body.append(stopNotice);
      let stopTimer,stopPending="";
      function stopMessage(text){
        stopNotice.textContent=text;stopNotice.hidden=false;
        clearTimeout(stopTimer);stopTimer=setTimeout(()=>stopNotice.hidden=true,5000);
      }
      stopButton.addEventListener("click",async()=>{
        const g=stationGeneration,rid=g?.requestId;
        if(!rid||g.terminal||g.threadId!==activeThreadId||stopPending)return;
        stopPending=rid;stopButton.disabled=true;
        stopMessage("Sending stop request…");
        const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),8000);
        try{
          const r=await fetch("/api/lalm_station/cancel",{method:"POST",credentials:"same-origin",cache:"no-store",headers:{"Content-Type":"application/json"},body:JSON.stringify({requestId:rid}),signal:controller.signal});
          const reply=await r.json();
          if(stationGeneration?.requestId!==rid)return;
          if(!r.ok||!reply.ok||reply.requestId!==rid)throw Error("Stop unconfirmed");
          if(reply.state==="CANCEL_REQUESTED"){
            stationGeneration.cancelRequested=true;
            stopMessage("Stop requested. Waiting for Station confirmation…");
          }else stopMessage(reply.state==="PERSISTING"?"Already saving this response.":"This request has already ended.");
        }catch{
          if(stationGeneration?.requestId===rid)stopMessage("Stop wasn’t confirmed. Check the connection and tap Stop again.");
        }finally{
          clearTimeout(timer);stopPending="";stopButton.disabled=false;scheduleStationSync(0);
        }
      });
'''

def interaction(src):
    if "// NATIVE_READING_V2" in src:return src
    def swap(a,b):
        nonlocal src
        src=once(src,a,b)
    swap('const distanceFromLatest=()=>',READING+'\n      const distanceFromLatest=()=>')
    swap('const nearLatest=distanceFromLatest()<72;', '''const nearLatest=distanceFromLatest()<10;
        if(reading()){followLatest=false;jumpLatest.hidden=distanceFromLatest()<2;return}''')
    swap('if(!node||!rid||responseStartAnchorRequestId===rid)return;', 'if(reading()||!node||!rid||responseStartAnchorRequestId===rid)return;')
    swap('if(!node.isConnected||String(stationGeneration?.requestId||"")!==rid)return;', 'if(reading()||!node.isConnected||String(stationGeneration?.requestId||"")!==rid)return;')
    swap('if(followLatest)requestAnimationFrame(()=>scrollToLatest("auto"));else syncLatestAffordance();','''if(followLatest&&!reading()){
          const epoch=scrollEpoch;
          requestAnimationFrame(()=>{if(epoch===scrollEpoch&&followLatest&&!reading())scrollToLatest("auto")});
        }else syncLatestAffordance();''')
    swap('if(wasTrusted&&responseStartAnchorActive()&&distanceFromLatest()<72)responseStartAnchorRequestId="";','if(wasTrusted&&!reading()&&responseStartAnchorActive()&&distanceFromLatest()<10)responseStartAnchorRequestId="";')
    swap('jumpLatest.addEventListener("click",()=>scrollToLatest("smooth"));','jumpLatest.addEventListener("click",()=>{releaseReading();scrollToLatest("auto")});')
    swap('resizeComposer(); followLatest=false; responseStartAnchorRequestId="";','resizeComposer(); releaseReading(); followLatest=false; responseStartAnchorRequestId="";')
    swap('if(body.dataset.renderedSource!==nextText){',r'''if(nextText.includes("\x60\x60\x60swrlz-native-packet")){
          checkpointBody(body,nextText,"live-"+g.requestId);
          delete body.dataset.renderedSource;
        }else if(body.dataset.renderedSource!==nextText){
          delete body._checkpointState;''')
    swap('stopButton.hidden=!!g.terminal;sendButton.hidden=!g.terminal;', '''stopButton.hidden=!!g.terminal;sendButton.hidden=!g.terminal;
        renderFeed();
        if(g.terminal&&g.cancelRequested&&stopNotice.textContent.includes("Stop requested"))
          stopMessage(g.terminalType==="FAILED"?"Request ended. Check the save status.":"Station confirmed the request ended.");''')
    idle=re.search(r'if\(existing\)existing.remove\(\);\s+setTopStatus\("ready","ready"\);',src)
    if not idle:raise ValueError("Idle controls drift")
    swap(idle[0],'''if(existing)existing.remove();
          stopButton.hidden=true;sendButton.hidden=false;
          if(committed&&g.cancelRequested&&stopNotice.textContent.includes("Stop requested"))stopMessage("Request ended. Response saved.");
          setTopStatus("ready","ready");''')
    swap('sendButton.disabled=false;sendButton.hidden=false;stopButton.hidden=true;scheduleStationSync()', '''sendButton.disabled=false;renderStationGeneration();scheduleStationSync()''')
    start=src.index('stopButton.addEventListener("click",async()=>')
    end=src.index('sendButton.addEventListener("click",commitDraftFromPrompt)',start)
    assert end-start<900
    src=src[:start]+STOP+src[end:]
    swap('const consumeGeneration = async response => {','''const consumeGeneration = async response => {
        const streamId=stationGeneration?.requestId;
        let streamText="";''')
    swap('stationGeneration.lastSeq=Number(event.seq||stationGeneration.lastSeq||0);','''if(stationGeneration.requestId!==streamId||(event.requestId&&event.requestId!==streamId)||stationGeneration.terminal)return;
            stationGeneration.lastSeq=Math.max(Number(event.seq||0),Number(stationGeneration.lastSeq||0));''')
    swap('if(event.type==="DELTA")stationGeneration.text=(stationGeneration.text||"")+String(event.text||"");','''if(event.type==="DELTA"){
              streamText+=String(event.text||"");
              if(streamText.startsWith(stationGeneration.text||""))stationGeneration.text=streamText;
            }''')
    swap('if(syncedGeneration && (!stationGeneration || syncedGeneration.requestId===stationGeneration.requestId || stationGeneration.terminal)) stationGeneration=syncedGeneration;', '''if(syncedGeneration){
          const old=stationGeneration;
          if(!old||old.requestId!==syncedGeneration.requestId&&old.terminal)stationGeneration=syncedGeneration;
          else if(old.requestId===syncedGeneration.requestId&&(syncedGeneration.terminal||!old.terminal)){
            if(!syncedGeneration.terminal&&old.text?.startsWith(syncedGeneration.text||""))syncedGeneration.text=old.text;
            stationGeneration=syncedGeneration;
          }
        }''')
    swap('if(stationAwaitingCommit || (stationGeneration&&!stationGeneration.terminal)) scheduleStationSync();','''if(stationGeneration?.terminalType==="CANCELLED"&&stationAwaitingCommit===stationGeneration.requestId)stationAwaitingCommit="";
          if(stationAwaitingCommit || (stationGeneration&&!stationGeneration.terminal)) scheduleStationSync(streamAbortController&&!stationGeneration?.cancelRequested?5000:900);''')
    return src
def render_progress(src):
    # Repair a legacy export where the snapshot assignment was accidentally
    # commented out by literal slash-n separators.
    src=re.sub(r"// Keep the last completed Station generation[^\n]*?stationGeneration=syncedGeneration;",
               lambda m:m[0].replace(r"\n","\n"),src)
    begin="/* NATIVE_RENDER_FEED_V1 */"
    end="/* END_NATIVE_RENDER_FEED */"
    if begin in src:
        src=src[:src.index(begin)]+FEED+src[src.index(end)+len(end):].lstrip("\n")
        return re.sub(r"(?m)^ *if\(/\^@render[^\n]+\n *void renderFeed\(requestId,stationGeneration.threadId\);","",src)
    return once(src,"/* NATIVE_UPLOAD_HOOK */",FEED+"/* NATIVE_UPLOAD_HOOK */")
