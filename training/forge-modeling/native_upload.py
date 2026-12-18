"""Install the device-local model viewer in the existing Station turn lifecycle."""
import re


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError("Native upload hook drift " + old[:44])
    return src.replace(old, new)


def station(src):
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
    src=render_progress(src)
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
  let active=null;
  const stages={
    EXPLICIT_RENDER:"I received the render instructions.",
    DESIGN:"I’m planning proportions and materials.",
    DIRECT:"I’m building the mesh directly from your character description.",
    DESIGN_OK:"I’ve built the component layout.",
    LOADING:"I’m checking the modeling service.",
    PREFILL:"I’m submitting the geometry request.",
    CONSTRUCTION:"I’m constructing the mesh.",
    PAINTING:"I’m generating UV textures.",
    MATERIALS:"I’ve prepared the textures.",
    MEMORY_WAIT:"I’m waiting for renderer memory.",
    MEMORY_SERIALIZE:"I’m freeing memory for the renderer.",
    BUILD:"I’m opening the renderer.",
    RENDER:"I’m capturing the model views.",
    WIREFRAME_READY:"I’ve captured the wireframe.",
    TEXTURE_UPLOAD:"I’m uploading the textures.",
    MATERIAL_VIEWS:"I’m rendering the material views.",
    VISION_ADMISSION:"I’m waiting for visual review capacity.",
    VISION_REVIEW:"I’m inspecting the rendered views.",
    VISION_RESULT:"I’ve received the visual review.",
    VISION_REPAIR:"I’m preparing a correction from the review.",
    CHECKPOINT:"I’m delivering the saved checkpoint.",
    AUTONOMOUS_CONTINUE:"I’m rendering a proposed correction.",
    VISION_COMPARE:"I’m comparing the revision with the saved model.",
    REGRESSION_REJECTED:"I’ve kept the previous checkpoint.",
    FAILED:"The renderer reported a failure."
  };
  async function follow(id,thread){
    active?.abort();
    const controller=active=new AbortController();
    let last=Date.now(),note="Request accepted. Waiting for a renderer update.",text="",safe="",ended=false;
    const current=()=>active===controller && stationGeneration?.requestId===id && stationGeneration.threadId===thread;
    function show(){
      if(!current() || stationGeneration.terminal){controller.abort();return;}
      if(activeThreadId!==thread)return;
      const g=stationGeneration;
      if(safe && (!g.text || safe.startsWith(g.text)) && safe!==g.text){
        g.text=safe;
        renderStationGeneration();
      }
      const row=document.querySelector(".station-live-message");
      if(!row)return;
      let box=row.querySelector(".native-render-update");
      if(!box){
        box=document.createElement("div");box.className="native-render-update";
        box.setAttribute("role","status");
        box.style.cssText="padding:10px 14px;color:#ddf9ff;background:#0b2039e8;border-radius:14px;margin:6px 0;white-space:pre-wrap";
        row.prepend(box);
      }
      const age=Math.floor((Date.now()-last)/1000);
      const value=age<30?note:note+"\nNo new render milestone for "+age+"s. "+(age>=90?"The request may be stalled. Check the activity log or use Stop.":"");
      if(box.textContent!==value)box.textContent=value;
    }
    const tick=setInterval(show,1000);
    try{
      show();
      const response=await fetch("/api/lalm_station/stream?requestId="+encodeURIComponent(id),
        {credentials:"same-origin",cache:"no-store",signal:controller.signal});
      if(!response.ok)throw Error("stream unavailable");
      const reader=response.body.getReader(),decoder=new TextDecoder();
      let pending="",packet=false;
      while(current()&&!ended){
        const {value,done}=await reader.read();
        pending+=decoder.decode(value,{stream:!done});
        const lines=pending.split("\n");pending=done?"":lines.pop();
        for(const line of lines){
          if(!line.trim())continue;
          let e;try{e=JSON.parse(line)}catch{continue}
          if(!current() || (e.requestId&&e.requestId!==id))continue;
          if(e.type==="STATUS" && /^NATIVE_MODEL_/.test(e.phase)){
            const key=e.phase.slice(13);
            let update=stages[key];
            if(key==="DECODING" && /^Authoring geometry program; \d+ characters generated\.$/.test(e.reason))update=e.reason;
            if(update && update!==note){
              last=Date.now();note=update;
              const g=stationGeneration;
              if(g.status?.at(-1)?.phase!==e.phase && (!e.seq || Number(e.seq)>=Number(g.lastSeq||0))){
                g.status=[...(g.status||[]),{type:"STATUS",phase:e.phase,reason:update,seq:e.seq}].slice(-256);
                renderStationGeneration();
              }
            }
          }
          if(e.type==="DELTA"&&typeof e.text==="string"){
            text+=e.text;
            if(e.text.includes("```swrlz-native-packet"))packet=true;
            if(packet && text.endsWith("\n```\n"))packet=false;
            if(!packet)safe=text;
          }
          if(["COMPLETE","COMPLETED","FAILED","CANCELLED"].includes(e.type)){
            ended=true;show();
            stationGeneration.terminal=true;stationGeneration.terminalType=e.type;
            renderStationGeneration();break;
          }
        }
        if(done)break;
        if(!ended)show();
      }
    }catch{ /* Station synchronization remains active if streaming disconnects. */ }
    finally{
      clearInterval(tick);
      if(current()){
        const box=document.querySelector(".station-live-message .native-render-update");
        if(ended||stationGeneration.terminal)box?.remove();
        else if(box)box.textContent="Live updates disconnected. Checking saved activity. No duplicate request sent.";
        scheduleStationSync(0);
      }
      controller.abort();
    }
  }
  return follow;
})();
/* END_NATIVE_RENDER_FEED */
'''


def render_progress(src):
    # Repair a legacy export where the snapshot assignment was accidentally
    # commented out by literal slash-n separators.
    src=re.sub(r"// Keep the last completed Station generation[^\n]*?stationGeneration=syncedGeneration;",
               lambda m:m[0].replace(r"\n","\n"),src)
    begin="/* NATIVE_RENDER_FEED_V1 */"
    end="/* END_NATIVE_RENDER_FEED */"
    if begin in src:
        return src[:src.index(begin)]+FEED+src[src.index(end)+len(end):].lstrip("\n")
    anchor="/* NATIVE_UPLOAD_HOOK */"
    src=once(src,anchor,FEED+anchor)
    match=re.search(r'if\s*\(accepted\.requestId\s*!==\s*requestId\)\s*throw new Error\("SEND_ACK_REQUEST_MISMATCH"\);',src)
    if not match:raise ValueError("Render acknowledgement hook drift")
    return once(src,match[0],match[0]+r'''
          if(/^@render\b/i.test(text) && !deviceModel && stationGeneration?.requestId===requestId)
            void renderFeed(requestId,stationGeneration.threadId);''')
