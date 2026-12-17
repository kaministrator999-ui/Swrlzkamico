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
        anchor = 'const renderConversation = thread => {'
        src = once(src, anchor, anchor + '''
        /* NATIVE_UPLOAD_HOOK */
        messageList.dataset.modelThread=thread?.id||"";''')
        match = re.search(r'(?:const\s+commitDraftFromPrompt\s*=\s*async\s*\(\s*\)\s*=>|async function commitDraftFromPrompt\(\))\s*\{',src)
        if not match:
            raise ValueError("Missing composer")
        src = once(src,match[0],match[0]+'''
        const deviceModel=window.swrlzUpload.prepare(prompt,currentThread(),
          typeof selectedImage!=="undefined"&&!!selectedImage ||
          typeof selectedProjectFiles!=="undefined"&&!!selectedProjectFiles.length);
        if(deviceModel===false)return false;''')
        anchor='messageId:userMessageId,assistantMessageId,'
        src=once(src,anchor,anchor+'...(deviceModel?{nativeUpload:await deviceModel(activeThreadId)}:{}),')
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
