#!/usr/bin/env python3
"""Run a sealed §E renderer in an isolated, unauthenticated Chromium session.

No production scene writes, external requests, credentials or alternate 3D
renderer. Geometry is constructed by the bounded native geometry worker.
The resulting packet includes the exact native JSON and actual viewport pixels.
"""
import base64
import gzip
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit, unquote

from swrlz_native_geometry import build, validate

LIVE=Path("/var/www/swrlz-engine")
ORIGIN="https://40.160.61.231"
RUNTIME="swrlz-engine-v11.552.js"
MAX_ASSET=16*1024*1024
MAX_PACKET=2600000
# Native capture is a constrained software-WebGL browser beside a resident
# Vision model. Retain desktop layout width; reduce renderbuffer area by 20%
# (1080x900 -> 1080x720) while leaving mesh, UVs and source pixels untouched.
CAPTURE_VIEWPORT=(1080,720)
# The editor reserves 133px for controls. Fit the resulting canvas to the
# 384 x 306 portrait sheet cells so wide letterboxing cannot shrink a figure.
CHARACTER_VIEWPORT=(1024,960)
EDITOR_STARTUP_TIMEOUT_MS=60000
_STARTUP_DIAGNOSTICS=None
# Exact, non-sensitive stage names for failure diagnosis. Never surface
# browser exception strings, model text, paths, or user scene content.
_CAPTURE_PHASE="preflight"
_RENDER_STAGES=frozenset((
    "preflight","build-model","browser-launch","editor-bootstrap",
    "editor-navigation","editor-startup-ready","editor-local-entry","editor-interactive",
    "wireframe-load","wireframe-capture","materials-load",
    "textures-upload","material-views","preview-composite","packet-encode"
))
CAPTURE_FAILURES=frozenset(("CAPTURE_API_UNAVAILABLE","CAPTURE_BLANK_REJECTED","CAPTURE_VALIDATION_REJECTED","CAPTURE_LOAD_REJECTED","CAPTURE_PART_IDS_MISMATCH","CAPTURE_SOURCE_MISMATCH","CAPTURE_CANVAS_UNAVAILABLE"))
class CaptureFailure(RuntimeError):pass
def failure_code(exc):
    if isinstance(exc,CaptureFailure) and str(exc) in CAPTURE_FAILURES:return str(exc)
    typ=type(exc).__name__
    if isinstance(exc,MemoryError):return "NATIVE_RENDER_MEMORY_PRESSURE"
    if isinstance(exc,TimeoutError) or typ=="TimeoutError":return "NATIVE_RENDER_TIMEOUT"
    if isinstance(exc,(ValueError,TypeError,KeyError)):return "NATIVE_RENDER_INVALID_DATA"
    if isinstance(exc,RuntimeError):return "NATIVE_RENDER_VALIDATION"
    return "NATIVE_RENDER_EXCEPTION"

def require(ok,reason):
    if not ok:raise RuntimeError(reason)
def sha(data):return hashlib.sha256(data).hexdigest()


# These exact module URLs are already part of the sealed §E runtime. The
# browser never contacts their hosts: fulfill with pinned local bytes only.
THREE_URL="https://cdn.jsdelivr.net/npm/three@0.169.0/+esm"
CONTROL_URLS={
    "https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/controls/OrbitControls.js/+esm":"OrbitControls",
    "https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/controls/TransformControls.js/+esm":"TransformControls",
}
VENDOR_SHA256="327690c90c4122aecdcdd74f172d7f04c883a71fb85a888c60f41efb34907966"
def load_vendor(root=None):
    root=Path(__file__).resolve().parent if root is None else Path(root)
    manifest=root/"native_three_vendor.json";bundle=root/"native_three_vendor.mjs"
    require(manifest.is_file() and bundle.is_file() and not manifest.is_symlink() and not bundle.is_symlink(),"Native offline vendor missing")
    require(manifest.stat().st_size<4096 and 100000<bundle.stat().st_size<4*1024*1024,"Native vendor size")
    receipt=json.loads(manifest.read_text());data=bundle.read_bytes()
    require(receipt.get("schema")=="swrlz-native-three-vendor-v1" and receipt.get("version")=="0.169.0"
        and receipt.get("threeIntegrity")=="sha512-Ed906MA3dR4TS5riErd4QBsRGPcx+HBDX2O5yYE5GqJeFQTPU+M56Va/f/Oph9X7uZo3W3o4l2ZhBZ6f6qUv0w=="
        and receipt.get("bytes")==len(data) and receipt.get("sha256")==VENDOR_SHA256
        and sha(data)==VENDOR_SHA256,"Native offline vendor integrity mismatch")
    return {THREE_URL:data,**{url:('export {'+name+'} from '+json.dumps(THREE_URL)+';\n').encode() for url,name in CONTROL_URLS.items()}}

def serve_vendor(route,modules,seen):
    url=route.request.url
    if route.request.method!="GET" or route.request.resource_type!="script" or url not in modules:return False
    route.fulfill(status=200,body=modules[url],headers={"Content-Type":"text/javascript; charset=utf-8",
        "Access-Control-Allow-Origin":ORIGIN,"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
    seen.add(url)
    return True

def check_vendor_browser():
    """Exercise all three actual module imports with egress blocked."""
    from playwright.sync_api import sync_playwright
    modules=load_vendor();seen=set();blocked=set()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
            proxy={"server":"http://127.0.0.1:9","bypass":""},
            args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
        ctx=browser.new_context(service_workers="block")
        try:
            def route(r):
                if serve_vendor(r,modules,seen):return
                if r.request.url==ORIGIN+"/native-vendor-qa" and r.request.method=="GET":
                    r.fulfill(status=200,content_type="text/html",body="<!doctype html><title>Offline vendor QA</title>");return
                blocked.add(r.request.url);r.abort()
            ctx.route("**/*",route);ctx.route_web_socket("**/*",lambda ws:ws.close())
            page=ctx.new_page();page.goto(ORIGIN+"/native-vendor-qa",timeout=15000)
            info=page.evaluate("""async urls=>{
                const [three,orbit,transform]=await Promise.all(urls.map(u=>import(u)));
                const camera=new three.PerspectiveCamera();
                return {revision:three.REVISION,renderer:typeof three.WebGLRenderer==='function',
                    sameOrbit:orbit.OrbitControls===three.OrbitControls,
                    sameTransform:transform.TransformControls===three.TransformControls,
                    camera:camera instanceof three.Object3D};
            }""",[THREE_URL,*CONTROL_URLS])
            require(info=={"revision":"169","renderer":True,"sameOrbit":True,"sameTransform":True,"camera":True}
                and seen==set(modules),"Offline Three.js browser import mismatch")
            print("SWRLZ_NATIVE_VENDOR_BROWSER_OK "+VENDOR_SHA256,flush=True)
        finally:ctx.close();browser.close()

# Read-only diagnostics in the private native-capture browser only. This
# restores observation of real Model Studio internals without republishing
# the editor, changing the scene loader or introducing an alternate renderer.
CAPTURE_ANCHOR="window.SWYRL_ENGINE_MODEL_VIEW=se460ModelView;"
CAPTURE_PROBE=r"""
window.SWRLZ_NATIVE_CAPTURE_PROBE=Object.freeze({
 validate:doc=>Array.isArray(doc?.parts)&&doc.parts.length<=MODEL_ATELIER_LIMIT&&doc.parts.every(p=>checkPart(p)),
 snapshot:()=>{const d=model();return d?structuredClone(d):null},
 ids:()=>modelRoot2?.children.filter(o=>o.isMesh&&o.userData?.atelierId).map(o=>o.userData.atelierId)||[],
 markCanvas:()=>{if(!renderer2?.domElement||!modelRoot2)return false;renderer2.domElement.setAttribute('data-swrlz-native-capture','true');return true},
 captureFrame:(quality,portrait=false)=>new Promise((resolve,reject)=>{
   const r=renderer2,canvas=r?.domElement;
   if(!canvas||!modelRoot2||typeof r.render!=='function'){reject(Error('Native framebuffer unavailable'));return}
   const original=r.render;
   let timer;
   const cleanup=()=>{clearTimeout(timer);if(r.render===wrapped)r.render=original};
   function wrapped(scene,camera,...args){
     let result;
     try{
       result=original.call(this,scene,camera,...args);
       // Capture the native onscreen drawing buffer before browser compositing
       // or WebGL buffer clearing. The actual model scene must be rendered.
       let root=modelRoot2;while(root?.parent)root=root.parent;
       if(scene!==root||r.getRenderTarget()!==null)return result;
       // A fitted figure can occupy half the sheet after the studio's
       // default orbit framing. Project its complete visible mesh envelope
       // for the capture only. Keep the editor camera and transforms intact.
       if(portrait){
         const full=portrait==='body';
         const picked=modelRoot2.children.filter(o=>o.isMesh&&o.visible&&o.userData?.atelierId&&
           (full||o.userData.atelierId==='face'));
         if(!picked.length)throw Error('Portrait target missing');
         const point=picked[0].position.clone();
         let left=Infinity,right=-Infinity,low=Infinity,high=-Infinity;
         for(const mesh of picked){
           const vertices=mesh.geometry.attributes.position;
           for(let j=0;j<vertices.count;j++){
             point.fromBufferAttribute(vertices,j).applyMatrix4(mesh.matrixWorld).project(camera);
             left=Math.min(left,point.x);right=Math.max(right,point.x);
             low=Math.min(low,point.y);high=Math.max(high,point.y);
           }
         }
         // Leave a margin on both axes, including wide weapons and flying hems.
         const span=Math.max(.001,high-low,right-left);
         const zoom=Math.min(24,(full?1.78:1.32)/span);
         const close=camera.clone(false);
         const crop=camera.projectionMatrix.clone().makeScale(zoom,zoom,1);
         crop.setPosition(-zoom*(left+right)/2,-zoom*(low+high)/2,0);
         close.projectionMatrix.premultiply(crop);
         close.projectionMatrixInverse.copy(close.projectionMatrix).invert();
         original.call(this,scene,close,...args);
       }
       const data=canvas.toDataURL('image/jpeg',quality);
       if(portrait)original.call(this,scene,camera,...args);
       cleanup();
       if(!data.startsWith('data:image/jpeg;base64,')||canvas.width<64||canvas.height<64)reject(Error('Invalid native framebuffer'));
       else resolve({jpeg:data.split(',')[1],width:canvas.width,height:canvas.height});
     }catch(e){cleanup();reject(e);throw e}
     return result;
   }
   timer=setTimeout(()=>{cleanup();reject(Error('Native framebuffer frame timeout'))},8000);
   r.render=wrapped;
 }),
 textureStatus:()=>{
   const expected=(model()?.parts||[]).filter(p=>!!p.uvPaintPNG);
   // The streaming loader allocates a white 1px GPU map before decode.
   // A WebGL allocation alone therefore cannot serve as a paint receipt.
   const queue=window.SWYRL_ENGINE_TEXTURE_QUEUE?.inspect?.();
   const settled=!queue||(!queue.queued&&!queue.decoding&&!queue.failed&&queue.ready>0&&queue.ready===queue.groups);
   let activeUploaded=0,failed=0;
   for(const p of expected){
     const mesh=modelRoot2?.children.find(o=>o.isMesh&&o.userData?.atelierId===p.id);
     const mats=Array.isArray(mesh?.material)?mesh.material:[mesh?.material];
     const maps=mats.map(m=>m?.map).filter(t=>t?.isTexture);
     if(!mesh||!maps.length){failed++;continue;}
     if(maps.every(t=>{
       const img=t.image;
       if(!img||!img.width||!img.height)return false;
       if(img.width===1&&img.height===1&&!(p.uvPaintSourceW===1&&p.uvPaintSourceH===1))return false;
       const props=renderer2?.properties?.get(t);
       return !!props?.__webglTexture&&props.__version===t.version;
     }))activeUploaded++;
   }
   return {activeGroups:expected.length,activeUploaded,failed,settled};
 }
});
"""
def capture_module(original):
    # Called on the receipt-checked runtime, in the isolated capture browser
    # only. Locate the editor's complete view export despite formatter changes.
    text=original.decode("utf8")
    exports=list(re.finditer(r'\bwindow\s*\.\s*SWYRL_ENGINE_MODEL_VIEW\s*=(?!=)',text))
    anchor=re.compile(r'\s*se460ModelView\s*;')
    stage=bool(re.search(r'\bstage\s*\.\s*append\s*\(\s*renderer2\s*\.\s*domElement\s*\)\s*;',text))
    check=bool(re.search(r'\bconst\s+se336BaseCheckPart\s*=\s*checkPart\s*;',text))
    view=anchor.match(text,exports[0].end()) if len(exports)==1 else None
    probe='SWRLZ_NATIVE_CAPTURE_PROBE' in text
    if not (view and stage and check and not probe):
        # Counts only. Never send source excerpts, projects or scene data to CI.
        report={token:text.count(token) for token in (
            "SWYRL_ENGINE_MODEL_VIEW","se460ModelView","se461ModelOrbitBounds",
            "SWYRL_ENGINE_MODEL_FORGE_RENDER","renderer2","modelRoot2","checkPart",
            "MODEL_ATELIER_LIMIT","se336BaseCheckPart","SWYRL_ENGINE_MODEL_CAMERA")}
        print("SWRLZ_NATIVE_WORKER_TRACE "+json.dumps(dict(
            case="capture-contract",bytes=len(original),sha256=sha(original),
            exports=len(exports),view=bool(view),stage=stage,check=check,probe=probe,
            markers=report)),file=sys.stderr,flush=True)
        raise RuntimeError("Native capture anchor drift")
    patched=(text[:view.end()]+CAPTURE_PROBE+text[view.end():]).encode()
    require(len(patched)<=MAX_ASSET,"Native capture module budget")
    return patched

def framebuffer_jpeg(page,quality,portrait=False):
    frame=page.evaluate("args=>window.SWRLZ_NATIVE_CAPTURE_PROBE.captureFrame(...args)",[quality,portrait])
    require(64<=frame["width"]<=8192 and 64<=frame["height"]<=8192,"Native framebuffer dimensions invalid")
    raw=base64.b64decode(frame["jpeg"],validate=True)
    require(raw[:2]==b"\xff\xd8" and 500<len(raw)<MAX_ASSET,"Native framebuffer JPEG missing")
    return raw

def has_portrait(parts):
    # A reference skin recipe changes the paint group, not the face target.
    # Restrict this to generated anatomy and its two recognized markings.
    groups=("Anatomy","Fine Anatomy","Fine Reference Skin slash","Fine Reference Skin star")
    return any(p["id"]=="face" and (p.get("group") in groups or
        re.fullmatch(r"Fauna [a-z]+ [a-z]+ face",p.get("group") or "")) for p in parts)

# The private worker requires the Model Forge inspection API. Pin the
# compatible native editor independently of public launcher packaging.
# An invalid installed archive is fatal, never a reason to switch sources.
PACK_NAME="native_capture_3e8a693d.zip"
PACK_SEAL="3e8a693d0d80e2fc706c4cd0012d7ea02913e46105d9ce782fbdbe1190b1cd94"

def _pack_manifest(data):
    require(sha(data)==PACK_SEAL,"Native capture manifest mismatch")
    manifest=json.loads(data)
    require(manifest.get("schema")=="swrlz-ovh-runtime-overlay-v1" and manifest.get("qaOnly") is False
            and manifest.get("vrInventoryR09",{}).get("deploymentApproved") is True,"Unapproved capture release")
    return manifest

def _asset(data,record):
    require(len(data)==record["bytes"] and len(data)<=MAX_ASSET and sha(data)==record["sha256"],
            "Native asset integrity mismatch")
    return data

def build_capture_pack(payload):
    """Package checked-in editor assets only, never a scene or live project."""
    import io,zipfile
    seal=(payload/"manifest.json").read_bytes()
    files=_pack_manifest(seal)["assets"]
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as archive:
        archive.writestr(zipfile.ZipInfo("manifest.json"),seal)
        for rel,record in sorted(files.items()):
            p=payload/"overlay"/rel
            require(not p.is_symlink() and p.is_file() and p.resolve().is_relative_to((payload/"overlay").resolve())
                    and p.stat().st_size<=MAX_ASSET,"Native capture input unavailable")
            archive.writestr(zipfile.ZipInfo(rel),_asset(p.read_bytes(),record))
    return out.getvalue()

def capture_assets(pack=None):
    """Return one verified source set. The legacy loose install is also used for local QA."""
    import io,zipfile
    if pack is None:
        path=Path(__file__).resolve().with_name(PACK_NAME)
        if path.is_symlink() or path.exists():
            require(not path.is_symlink() and path.is_file() and path.stat().st_size<=MAX_ASSET*2,
                    "Invalid native capture package")
            pack=path.read_bytes()
    if pack is not None:
        with zipfile.ZipFile(io.BytesIO(pack)) as archive:
            members=archive.infolist()
            require(all(0<=i.file_size<=MAX_ASSET and i.compress_type==zipfile.ZIP_STORED for i in members),
                    "Invalid native capture entries")
            manifest=_pack_manifest(archive.read("manifest.json"))
            files=manifest["assets"]
            require(sorted(archive.namelist())==sorted([*files,"manifest.json"]),"Unexpected native capture entry")
            assets={rel:_asset(archive.read(rel),record) for rel,record in files.items()}
        def read(rel):
            require(rel in assets,"Asset unavailable")
            return assets[rel]
        origin="sealed-worker"
    else:
        receipt_path=LIVE/".swrlz-starter-receipt.json"
        if not receipt_path.is_file():receipt_path=LIVE/"SOURCE.json"
        manifest=json.loads(receipt_path.read_text())
        def read(rel):
            p=LIVE/rel
            require(p.resolve().is_relative_to(LIVE.resolve()) and p.is_file(),"Asset unavailable")
            require(p.stat().st_size<=MAX_ASSET,"Asset budget exceeded")
            data=p.read_bytes()
            return _asset(data,manifest["assets"][rel]) if rel in manifest.get("assets",{}) else data
        origin="editor-directory"
    for rel in ("modeler.html",RUNTIME):
        require(rel in manifest.get("assets",{}),"Native renderer not sealed")
        read(rel)
    return origin,manifest,read


def render(doc,stats):
    global _CAPTURE_PHASE,_STARTUP_DIAGNOSTICS
    _STARTUP_DIAGNOSTICS=None
    from playwright.sync_api import sync_playwright
    require(os.geteuid()!=0,"Browser worker must not run as root")
    origin,manifest,read=capture_assets()
    modules=load_vendor();vendor_seen=set()
    served={};missing=[];errors=[];blocked_scripts=set()
    original_runtime=read(RUNTIME)
    runtime_for_capture=capture_module(original_runtime)
    _CAPTURE_PHASE="browser-launch"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,
            chromium_sandbox=True,proxy={"server":"http://127.0.0.1:9","bypass":""},
            args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--use-angle=swiftshader",
                  "--enable-unsafe-swiftshader","--disable-background-networking"],timeout=20000)
        character=has_portrait(doc["parts"])
        width,height=CHARACTER_VIEWPORT if character else CAPTURE_VIEWPORT
        context=browser.new_context(viewport={"width":width,"height":height},
            device_scale_factor=1,service_workers="block",accept_downloads=False)
        context.set_default_timeout(15000)
        def route(r):
            if serve_vendor(r,modules,vendor_seen):return
            u=urlsplit(r.request.url)
            if u.scheme+"://"+u.netloc!=ORIGIN or r.request.method!="GET":
                if r.request.resource_type=="script" and len(blocked_scripts)<100:blocked_scripts.add(r.request.url)
                r.abort();return
            rel=unquote(u.path).lstrip("/") or "modeler.html"
            if not re.fullmatch(r"[A-Za-z0-9_. /§-]+",rel) or ".." in rel.split("/") or rel.startswith("."):
                r.abort();return
            try:data=read(rel)
            except (OSError,RuntimeError):
                missing.append(rel);r.fulfill(status=404,body="Not found");return
            if rel==RUNTIME:
                require(data==original_runtime,"Native runtime changed during capture")
                data=runtime_for_capture
            served[rel]=sha(data)
            mime={".js":"text/javascript",".mjs":"text/javascript",".glb":"model/gltf-binary"}.get(Path(rel).suffix,mimetypes.guess_type(rel)[0] or "application/octet-stream")
            r.fulfill(status=200,body=data,headers={"Content-Type":mime,"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
        context.route("**/*",route)
        context.route_web_socket("**/*",lambda ws:ws.close())
        page=context.new_page()
        page.on("pageerror",lambda e:errors.append(str(e)[:160]))
        page.on("popup",lambda p:p.close())
        page.on("dialog",lambda d:d.dismiss())
        try:
            _CAPTURE_PHASE="editor-navigation"
            nav=page.goto(ORIGIN+"/modeler.html?serverqa=1",wait_until="domcontentloaded",timeout=45000)
            require(nav.status==200 and sha(nav.body())==sha(read("modeler.html")),"Native entry hash mismatch")
            _CAPTURE_PHASE="editor-startup-ready"
            try:
                page.wait_for_function("!!window.SWRLZ_FORGE_BUILD?.version && !!window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready",
                    polling=250,timeout=EDITOR_STARTUP_TIMEOUT_MS)
            except Exception:
                # Only fixed booleans and counters: no URLs, project content,
                # raw exception text, credentials or browser storage.
                _STARTUP_DIAGNOSTICS={"runtimeServed":RUNTIME in served,"pageErrors":min(len(errors),100),
                    "missingAssets":min(len(set(missing)),100),"blockedScripts":len(blocked_scripts),
                    "vendorModules":len(vendor_seen)}
                try:
                    state=page.evaluate("""()=>({buildReady:!!window.SWRLZ_FORGE_BUILD?.version,
                        startupApi:typeof window.SWYRL_ENGINE_STARTUP_476?.inspect==='function',
                        startupReady:!!window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready,
                        startupGate:!!document.getElementById('se476StartupGate'),
                        modelerApi:!!window.SWYRL_ENGINE_WORKSPACES})""")
                    _STARTUP_DIAGNOSTICS.update({k:bool(v) for k,v in state.items()})
                except Exception:pass
                raise
            _CAPTURE_PHASE="editor-local-entry"
            require(page.locator("#seChatFrame").count()==0,"Unexpected chat iframe in isolated renderer")
            # Account traffic is intentionally blocked. The normal startup
            # button can become covered by the full-screen offline gate.
            # Both controls invoke the same engine-owned continueLocal handler.
            # Never force a click or bypass account/project state.
            gate=page.locator("#se476StartupGate")
            if gate.is_visible():
                from playwright.sync_api import TimeoutError as BrowserTimeout
                offline=page.locator("#se476OfflineContinue")
                normal=page.locator("#se476ContinueLocal")
                selected="offline" if offline.is_visible() else "local"
                try:
                    (offline if selected=="offline" else normal).click(timeout=5000)
                except BrowserTimeout:
                    if not gate.is_visible():
                        selected="completed"
                    elif offline.is_visible():
                        offline.click(timeout=5000)
                        selected="offline"
                    else:
                        raise
                print("SWRLZ_NATIVE_STAGE "+("LOCAL_ENTRY_OFFLINE" if selected=="offline" else "LOCAL_ENTRY_NORMAL"),file=sys.stderr,flush=True)
            _CAPTURE_PHASE="editor-interactive"
            page.wait_for_function("document.getElementById('se476StartupGate')?.hidden===true && window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.finished===true && document.documentElement.classList.contains('se127-editor-ready')",timeout=35000)
            if page.locator("#seReleaseNotesDialog[open]").count():page.locator("#seReleaseNotesClose").click()
            # Existing native modeler route creates an isolated scratch document.
            def install_model(source):
                # Send one compact JSON argument. Per-number protocol objects
                # otherwise duplicate every vertex and index in Python and Node.
                payload=json.dumps(source,ensure_ascii=False,separators=(",",":"),allow_nan=False)
                receipt=page.evaluate("""payload=>{
              const doc=JSON.parse(payload);
              const ws=window.SWYRL_ENGINE_WORKSPACES,r=window.SWRLZ_NATIVE_CAPTURE_PROBE;
              if(!ws?.modelerActive?.()||!ws.loadStandaloneModel||!r?.validate||!r?.snapshot)return {failure:'CAPTURE_API_UNAVAILABLE'};
              const blank={schema:'swyrl-model-atelier-v1',name:'Production scratch',parts:[],meshGroups:[],references:[],poseFrames:[],poseNeutral:{},editedAt:'local'};
              if(!ws.loadStandaloneModel(blank)||ws.scratchModel()?.parts?.length!==0)return {failure:'CAPTURE_BLANK_REJECTED'};
              if(!r.validate(doc))return {failure:'CAPTURE_VALIDATION_REJECTED'};
              if(!ws.loadStandaloneModel(doc))return {failure:'CAPTURE_LOAD_REJECTED'};
              document.getElementById('projectHub')?.classList.remove('show');
              const actual=r.snapshot();
              const ids=r.ids().sort(),expected=doc.parts.map(p=>p.id).sort();
              if(JSON.stringify(ids)!==JSON.stringify(expected)||!actual||actual.parts.length!==doc.parts.length)return {failure:'CAPTURE_PART_IDS_MISMATCH'};
              for(const part of doc.parts){
                const got=actual.parts.find(p=>p.id===part.id);
                for(const key of ['kind','position','rotation','scale','color','material','topologyMesh',...['uvPaintPNG','uvPaintSourceW','uvPaintSourceH','uvPaintSourceBytes','uvPaintOffset'].filter(k=>Object.hasOwn(part,k))]){
                  if(JSON.stringify(got?.[key])!==JSON.stringify(part[key]))return {failure:'CAPTURE_SOURCE_MISMATCH'};
                }
              }
              if(!r.markCanvas())return {failure:'CAPTURE_CANVAS_UNAVAILABLE'};
              return {build:String(window.SWRLZ_FORGE_BUILD.version),ids};
            }""",payload)
                if receipt.get("failure"):raise CaptureFailure(receipt["failure"])
                return receipt
            # Phase 1: exact same geometry in a material-free scratch document.
            # Serialization is the copy boundary. Share read-only mesh arrays.
            bare={**doc,"parts":[{k:v for k,v in p.items()
                    if not k.startswith("uvPaint") and k!="pbrSurface"} for p in doc["parts"]]}
            _CAPTURE_PHASE="wireframe-load"
            install=install_model(bare)
            del bare
            require(install["build"] and len(install["ids"])==stats["parts"],"Native geometry load receipt missing")
            canvas=page.locator('canvas[data-swrlz-native-capture="true"]')
            canvas.wait_for(state="visible")
            page.evaluate("""()=>{
                const c=window.SWYRL_ENGINE_MODEL_CAMERA,v=window.SWYRL_ENGINE_MODEL_VIEW;
                if(!v?.setMode('wireframe')||!c?.setView('three')||!c?.frame('all',true))throw Error('Wireframe capture failed');
            }""")
            page.wait_for_function("window.SWYRL_ENGINE_MODEL_VIEW?.inspect?.()?.mode==='wireframe'")
            page.evaluate("()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)))")
            page.wait_for_timeout(180)
            _CAPTURE_PHASE="wireframe-capture"
            wire_raw=framebuffer_jpeg(page,.82,"body" if character else False)
            wire=page.evaluate("""src=>new Promise((ok,bad)=>{
                const im=new Image();im.onerror=bad;im.onload=()=>{
                    const c=document.createElement('canvas');c.width=420;c.height=Math.max(1,Math.round(im.height*420/im.width));
                    const ctx=c.getContext('2d');ctx.drawImage(im,0,0,c.width,c.height);
                    const p=ctx.getImageData(0,0,c.width,c.height).data;let lo=255,hi=0;for(let i=0;i<p.length;i+=16){let x=(p[i]+p[i+1]+p[i+2])/3;lo=Math.min(lo,x);hi=Math.max(hi,x)}
                    let data='';for(const q of [.68,.52,.38,.25,.16]){data=c.toDataURL('image/jpeg',q).split(',')[1];if(data.length<14000)break}
                    ok({jpeg:data,contrast:hi-lo});
                };im.src='data:image/jpeg;base64,'+src;
            })""",base64.b64encode(wire_raw).decode())
            require(wire["contrast"]>12 and len(wire["jpeg"])<18000,"Wireframe preview is blank or exceeds budget")
            wire_bytes=base64.b64decode(wire["jpeg"],validate=True)
            require(wire_bytes[:2]==b"\xff\xd8","Wireframe JPEG missing")
            print("SWRLZ_NATIVE_STAGE WIREFRAME_READY",file=sys.stderr,flush=True)
            # Phase 2: load the finished document, verify exact topology and UV
            # maps in the native snapshot, then wait for actual GPU upload.
            _CAPTURE_PHASE="materials-load"
            print("SWRLZ_NATIVE_STAGE MATERIAL_LOAD",file=sys.stderr,flush=True)
            install=install_model(doc)
            require(install["build"] and len(install["ids"])==stats["parts"],"Native load receipt missing")
            texture_count=sum(bool(p.get("uvPaintPNG")) for p in doc["parts"])
            page.evaluate("()=>{if(!window.SWYRL_ENGINE_MODEL_VIEW?.setMode('shaded'))throw Error('Material view unavailable')}")
            texture_receipt={"parts":texture_count,"activeGroups":0,"activeUploaded":0}
            _CAPTURE_PHASE="textures-upload"
            print("SWRLZ_NATIVE_STAGE MATERIAL_UPLOAD",file=sys.stderr,flush=True)
            if texture_count:
                # Model Studio can replace materials while async uploads settle.
                # Require two complete frames and reuse the checked snapshot
                # instead of racing a second query as the editor rebuilds.
                q=page.evaluate("""count=>new Promise((resolve,reject)=>{
                  let consecutive=0,frame;
                  const timeout=setTimeout(()=>{
                    cancelAnimationFrame(frame);
                    reject(Error("Native texture upload did not stabilize"));
                  },45000);
                  const check=()=>{
                    const q=window.SWRLZ_NATIVE_CAPTURE_PROBE?.textureStatus?.();
                    const ready=q&&q.settled&&q.activeGroups===count&&q.activeUploaded===count&&q.failed===0;
                    consecutive=ready?consecutive+1:0;
                    if(consecutive>=2){clearTimeout(timeout);resolve(q);return;}
                    frame=requestAnimationFrame(check);
                  };
                  frame=requestAnimationFrame(check);
                })""",texture_count)
                require(q["activeUploaded"]==q["activeGroups"]==texture_count and q["failed"]==0 and q["settled"],"Native texture upload receipt incomplete")
                texture_receipt.update({"activeGroups":q["activeGroups"],"activeUploaded":q["activeUploaded"]})
            print("SWRLZ_NATIVE_STAGE MATERIAL_VIEWS",file=sys.stderr,flush=True)
            _CAPTURE_PHASE="material-views"
            frames=[];views=[];portraits=[]
            canvas=page.locator('canvas[data-swrlz-native-capture="true"]')
            canvas.wait_for(state="visible")
            for label,preset in (("Front","front"),("Side","right"),("Rear","back"),("Three-quarter","three")):
                page.evaluate("""preset=>{
                  const camera=window.SWYRL_ENGINE_MODEL_CAMERA,view=window.SWYRL_ENGINE_MODEL_VIEW;
                  if(!camera?.inspect?.()?.ready||!view?.inspect?.()?.available)throw Error('Native camera unavailable');
                  if(!view.setMode('shaded')||!camera.setView(preset)||!camera.frame('all',true))throw Error('Native camera rejected view '+preset);
                }""",preset)
                page.wait_for_function("preset=>window.SWYRL_ENGINE_MODEL_CAMERA?.inspect?.()?.view===preset",arg=preset)
                page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
                page.wait_for_timeout(180)
                raw=framebuffer_jpeg(page,.85,"body" if character else False)
                require(raw[:2]==b"\xff\xd8" and len(raw)>500,"Native viewport JPEG missing")
                frames.append(base64.b64encode(raw).decode())
                print("SWRLZ_NATIVE_STAGE VIEW_"+preset.upper(),file=sys.stderr,flush=True)
                if character and preset in ("front","three"):
                    portraits.append(base64.b64encode(framebuffer_jpeg(page,.91,portrait=True)).decode())
                    print("SWRLZ_NATIVE_STAGE DETAIL_"+preset.upper(),file=sys.stderr,flush=True)
                views.append({"view":label,"sha256":sha(raw)})
            require(len({v["sha256"] for v in views})>=3,"Native views did not change")
            print("SWRLZ_NATIVE_FRAMEBUFFER_CAPTURE_OK wireframe+four-material-views",file=sys.stderr,flush=True)
            require(sha(original_runtime)==manifest["assets"][RUNTIME]["sha256"] and served.get(RUNTIME)==sha(runtime_for_capture),"Native capture source receipt mismatch")
            # Compose only captured native viewport pixels; no 3D scene is rendered here.
            _CAPTURE_PHASE="preview-composite"
            result=page.evaluate("""frames=>Promise.all(frames.map(src=>new Promise((ok,bad)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=bad;im.src='data:image/jpeg;base64,'+src;}))).then(images=>{
              const c=document.createElement('canvas');c.width=768;c.height=332*(images.length/2);const ctx=c.getContext('2d',{willReadFrequently:true});
              const names=['FRONT','SIDE','REAR','THREE-QUARTER','FACE','PROFILE DETAIL'];const measurements=[];
              images.forEach((im,i)=>{const x=(i%2)*384,y=Math.floor(i/2)*332;ctx.fillStyle='#141827';ctx.fillRect(x,y,384,332);const s=Math.min(384/im.width,306/im.height),w=im.width*s,h=im.height*s;ctx.drawImage(im,x+(384-w)/2,y+24+(306-h)/2,w,h);const p=ctx.getImageData(x,y+24,384,306).data;let min=255,max=0;for(let j=0;j<p.length;j+=16){const v=(p[j]+p[j+1]+p[j+2])/3;min=Math.min(min,v);max=Math.max(max,v)}measurements.push(max-min);ctx.fillStyle='#e5e7ef';ctx.font='13px sans-serif';ctx.fillText(names[i],x+10,y+17);});
              let data='';for(const q of [.91,.85,.80,.76,.68,.60,.52,.45,.38,.32,.22,.16]){data=c.toDataURL('image/jpeg',q).split(',')[1];if(data.length<(images.length>4?57000:32000))break}
              return {jpeg:data,measurements};
            })""",frames+portraits)
            require(min(result["measurements"])>12,"Blank native viewport pixels")
            image=base64.b64decode(result["jpeg"],validate=True)
            require(image[:2]==b"\xff\xd8" and len(image)<=45000,"Preview byte budget exceeded")
            return {"renderer":"§E","build":install["build"],"viewReceipts":views,
                    "previewSha256":sha(image),"previewJpeg":result["jpeg"],
                    "wireframeSha256":sha(wire_bytes),"wireframeJpeg":wire["jpeg"],"textureReceipt":texture_receipt,
                    "visualReview":"wireframe-and-material-capture-only",
                    "activeProjectApply":"not_run","rendererSourceSha256":sha(original_runtime),
                    "rendererSource":origin,"rendererEntrySha256":sha(read("modeler.html")),
                    "rendererServedSha256":sha(runtime_for_capture),"rendererProbeSha256":sha(CAPTURE_PROBE.encode()),
                    "pageErrorCount":len(errors),"missingAssetCount":len(missing),
                    "offlineVendorSha256":VENDOR_SHA256,"offlineVendorModules":len(vendor_seen)}
        finally:
            context.close();browser.close()

def run(kind,revision=False):
    global _CAPTURE_PHASE
    _CAPTURE_PHASE="build-model"
    if revision:
        original=sys.stdin.buffer.read(9000001)
        require(len(original)<=9000000,'Revision input exceeds budget')
        doc=json.loads(original)
        stats,raw=validate(doc)
        require(raw==original,'Revision source bytes changed')
    else:
        doc,stats,raw=build(kind)
    render_result=render(doc,stats)
    packet={"schema":"swrlz-native-production-packet-v1","name":doc["name"],"family":kind,
            "modelEncoding":"gzip+base64","modelGzip":base64.b64encode(gzip.compress(raw,mtime=0)).decode(),
            "geometry":stats,**render_result}
    _CAPTURE_PHASE="packet-encode"
    encoded=json.dumps(packet,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    require(len(encoded.encode())<=MAX_PACKET,"Native chat packet exceeds budget")
    return encoded

if __name__=="__main__":
    try:
        require(len(sys.argv) in (2,3) and sys.argv[1] in ("cube","sword","authored") and (len(sys.argv)==2 or sys.argv[2]=="--revision-stdin") and (sys.argv[1]!="authored" or len(sys.argv)==3),"Unsupported native worker input")
        print(run(sys.argv[1],len(sys.argv)==3),flush=True)
    except Exception as exc:
        # Never echo Playwright/JS exception text, browser URLs, source JSON,
        # or raw tracebacks into chat or the deployment log.
        stage=_CAPTURE_PHASE if _CAPTURE_PHASE in _RENDER_STAGES else "preflight"
        print(json.dumps({"error":type(exc).__name__[:48],
                          "code":failure_code(exc),"stage":stage,
                          **({"startupDiagnostics":_STARTUP_DIAGNOSTICS} if stage=="editor-startup-ready" and _STARTUP_DIAGNOSTICS is not None else {})}),flush=True)
        sys.exit(1)
