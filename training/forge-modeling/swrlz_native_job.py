"""Request-owned subprocess bridge for bounded native asset production.

The acknowledgment and status events are streamed before and during the
isolated render job. The worker executes reviewed source, never model output.
One renderer process at a time; no mutation of an active user project.
"""
import base64
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent
BROWSER_PYTHON=Path("/srv/swrlz/browser-venv/bin/python")
MAX_PACKET=2600000
# Bound both transport and decoded model sizes independently.
WORKER_DEADLINE=150  # 60s editor readiness plus bounded capture/cleanup; memory guard stays active.
PACKET_START="\n\n"+chr(96)*3+"swrlz-native-packet\n"
PACKET_END="\n"+chr(96)*3+"\n"

def supported_family(prompt,match):
    target=match.get("asset","")
    if re.search(r"\b(?:cube)\b",target,re.I):
        return "cube"
    if re.search(r"\b(?:sword|weapon)\b",target,re.I) and re.search(r"\b(?:sword|Eclipse Sovereign)\b",prompt,re.I):
        return "sword"
    return None

def _profile_fields(profile):
    """Only controlled labels and bounded spans. No image data, names or prompts."""
    if not isinstance(profile,dict):return {}
    from native_reference_v1 import OPTIONS
    from native_landmarks_v1 import _LIMITS
    raw=profile.get("style")
    style={k:raw[k] for k,opts in OPTIONS.items() if raw.get(k) in opts} if isinstance(raw,dict) else {}
    raw=profile.get("spans")
    spans={}
    if isinstance(raw,dict):
        ranges={view+" "+role:limits[i] for role,limits in _LIMITS.items()
                for i,view in enumerate(("front","side"),1)}
        ranges["front drape"]=(.255,.47)
        for key,(lo,hi) in ranges.items():
            x=raw.get(key)
            if type(x) in (int,float) and lo<=x<=hi:spans[key]=round(x,5)
    return {k:v for k,v in (("style",style),("spans",spans)) if v}

def reference_profile(style,observation):
    """Summarize the selected subject after explicit user overrides."""
    from statistics import median
    from native_landmarks_v1 import validated_landmarks
    groups={}
    for _,view,role,left,_,right,_ in validated_landmarks(observation.get("landmarks"),4):
        groups.setdefault(view+" "+role,[]).append(right-left)
    spans={k:median(v) for k,v in groups.items()}
    spans["front drape"]=observation.get("drape_width")
    return _profile_fields({"style":style,"spans":spans})

def saved_profile(packet):
    """Use only the same owner-selected revision as the geometry."""
    if not isinstance(packet,dict) or packet.get("family")!="authored":return {}
    profile=packet.get("referenceProfile")
    if not isinstance(profile,dict):return {}
    digest=profile.get("sourceSha256")
    if (not isinstance(digest,str) or not re.fullmatch("[a-f0-9]{64}",digest)
            or digest!=(packet.get("geometry") or {}).get("sha256")):return {}
    fields=_profile_fields(profile)
    return dict(fields,sourceSha256=digest) if fields else {}

def _attach_profile(packet,profile):
    if not isinstance(profile,dict) or packet.get("family")!="authored":return
    lineage=packet.get("lineage")
    if lineage:
        if not profile.get("sourceSha256") or profile["sourceSha256"]!=lineage.get("parentSha256"):return
    elif "sourceSha256" in profile:return
    fields=_profile_fields(profile)
    if fields:packet["referenceProfile"]=dict(fields,sourceSha256=packet["geometry"]["sha256"])

def packet_from_output(raw):
    if len(raw)>MAX_PACKET+1024:
        raise ValueError("Native worker output exceeds budget")
    packet=json.loads(raw)
    if packet.get("schema")!="swrlz-native-production-packet-v1" or packet.get("renderer")!="§E":
        raise ValueError("Native worker returned no verified production packet")
    if packet.get("activeProjectApply")!="not_run" or len(packet.get("viewReceipts",[]))!=4:
        raise ValueError("Native render receipt incomplete")
    if not re.fullmatch("[a-f0-9]{64}",packet.get("rendererSourceSha256","")):
        raise ValueError("Native renderer source receipt missing")
    if "rendererServedSha256" in packet or "rendererProbeSha256" in packet:
        if not all(re.fullmatch("[a-f0-9]{64}",packet.get(k,"")) for k in ("rendererServedSha256","rendererProbeSha256")):
            raise ValueError("Native capture transform receipt missing")
    compressed=base64.b64decode(packet["modelGzip"],validate=True)
    # Limit decompression using an explicit bounded read.
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as z:
        model=z.read(9000001)
    if len(model)>9000000 or hashlib.sha256(model).hexdigest()!=packet["geometry"]["sha256"]:
        raise ValueError("Native model source hash mismatch")
    data=json.loads(model)
    if data.get("schema")!="swyrl-model-atelier-v1" or "model" in data or len(data.get("parts",[]))!=packet["geometry"]["parts"]:
        raise ValueError("Native document mismatch")
    jpg=base64.b64decode(packet["previewJpeg"],validate=True)
    if not jpg.startswith(b"\xff\xd8") or hashlib.sha256(jpg).hexdigest()!=packet["previewSha256"]:
        raise ValueError("Native preview hash mismatch")
    if "wireframeJpeg" in packet:
        wire=base64.b64decode(packet["wireframeJpeg"],validate=True)
        if len(wire)>15000 or not wire.startswith(b"\xff\xd8") or hashlib.sha256(wire).hexdigest()!=packet.get("wireframeSha256"):raise ValueError("Native wireframe hash mismatch")
        receipt=packet.get("textureReceipt",{})
        expected=sum(bool(p.get("uvPaintPNG")) for p in data["parts"])
        if receipt.get("parts")!=expected:raise ValueError("Native texture receipt mismatch")
        if expected and (not receipt.get("activeGroups") or receipt.get("activeGroups")!=receipt.get("activeUploaded")):raise ValueError("Native texture upload incomplete")
    quality=packet.get("qualityReview")
    if quality is not None:
        if not isinstance(quality,dict) or quality.get("verdict") not in ("acceptable","revise","unavailable"):
            raise ValueError("Invalid quality review receipt")
        correction=quality.get("correction")
        if correction not in ("not-needed","not-applied","failed-kept-initial","captured"):
            raise ValueError("Invalid quality correction receipt")
        if quality["verdict"]!="unavailable":
            digest=quality.get("reviewedWireframeSha256","")
            if not re.fullmatch("[a-f0-9]{64}",digest) or (correction!="captured" and digest!=packet.get("wireframeSha256")):
                raise ValueError("Quality review source mismatch")
    if "referenceProfile" in packet:
        profile=saved_profile(packet)
        if profile:packet["referenceProfile"]=profile
        else:packet.pop("referenceProfile")
    return packet

def acquire_worker():
    path=Path(tempfile.gettempdir())/("swrlz-native-render-"+str(os.getuid()))
    try:path.mkdir(mode=0o700)
    except FileExistsError:pass
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
        raise RuntimeError("Native worker lock directory unsafe")
    fd=os.open(path/"worker.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BaseException:os.close(fd);raise
    return fd

def status(phase,reason):
    return {"type":"STATUS","phase":phase,"reason":reason}

def stop(proc):
    if proc is not None and proc.poll() is None:
        try:os.killpg(proc.pid,signal.SIGTERM)
        except ProcessLookupError:pass
        try:proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            proc.wait(timeout=4)

def renderer_failure(raw,returncode,last_stage):
    """Only return fixed allowlisted details; never quote the worker's text."""
    stages={"preflight","build-model","browser-launch","editor-bootstrap",
            "editor-navigation","editor-startup-ready","editor-local-entry","editor-interactive",
            "wireframe-load","wireframe-capture","materials-load",
            "textures-upload","material-views","preview-composite","packet-encode"}
    codes={"NATIVE_RENDER_MEMORY_PRESSURE","NATIVE_RENDER_TIMEOUT",
           "NATIVE_RENDER_INVALID_DATA","NATIVE_RENDER_VALIDATION",
           "NATIVE_RENDER_EXCEPTION","CAPTURE_API_UNAVAILABLE","CAPTURE_BLANK_REJECTED","CAPTURE_VALIDATION_REJECTED","CAPTURE_LOAD_REJECTED","CAPTURE_PART_IDS_MISMATCH","CAPTURE_SOURCE_MISMATCH","CAPTURE_CANVAS_UNAVAILABLE"}
    try:
        payload=json.loads(raw)
        code=payload.get("code")
        stage=payload.get("stage")
    except (ValueError,TypeError,AttributeError):
        code=None;stage=None
    if not isinstance(code,str) or code not in codes:
        code="NATIVE_RENDER_PROCESS_KILLED" if returncode is not None and returncode<0 else "NATIVE_RENDER_WORKER_EXIT"
    if not isinstance(stage,str) or stage not in stages:
        stage={"NATIVE_MODEL_WIREFRAME_READY":"wireframe-capture",
               "NATIVE_MODEL_TEXTURE_UPLOAD":"textures-upload",
               "NATIVE_MODEL_MATERIAL_VIEWS":"material-views"}.get(last_stage,"preflight")
    return code,stage

def startup_failure_details(raw):
    """Allow only bounded readiness booleans and aggregate counts from worker."""
    try:
        d=json.loads(raw).get("startupDiagnostics")
        if not isinstance(d,dict):return ""
    except (ValueError,TypeError,AttributeError):return ""
    keys=("runtimeServed","buildReady","startupApi","startupReady","startupGate","modelerApi")
    counts=("pageErrors","missingAssets","blockedScripts","vendorModules")
    safe={k:d[k] for k in keys if type(d.get(k)) is bool}
    safe.update({k:d[k] for k in counts if type(d.get(k)) is int and 0<=d[k]<=100})
    return " "+",".join(k+"="+str(int(v)) for k,v in safe.items()) if safe else ""

class NativeMemoryPressure(MemoryError):
    """Transient host capacity loss, not a rejected geometry candidate."""

def _wait_render_headroom(rt,*,clock=time.monotonic,sleep=time.sleep):
    # No worker or Vision lease is held here. The existing resident manager
    # may reclaim idle memory using its normal eviction policy.
    deadline=clock()+30
    stable=0
    last_report=None
    while True:
        available=rt.available()
        stable=stable+1 if available>=int(3.5*rt.GIB) else 0
        if stable>=3:return
        now=clock()
        if now>=deadline:
            yield status("NATIVE_MODEL_RENDER_REJECTED","NATIVE_RENDER_MEMORY_PRESSURE stage=admission availableGiB="+str(round(available/rt.GIB,3)))
            raise NativeMemoryPressure("NATIVE_RENDER_MEMORY_PRESSURE")
        if last_report is None or now-last_report>=4:
            yield status("NATIVE_MODEL_MEMORY_WAIT","Waiting for stable renderer memory headroom; availableGiB="+str(round(available/rt.GIB,3)))
            last_report=now
        sleep(1)

def _capture_with_recovery(family,revision,capture,wait_headroom,recover=None):
    if family!="authored":return (yield from capture(family,revision))
    try:
        yield from wait_headroom()
        return (yield from capture(family,revision))
    except NativeMemoryPressure:
        # The first worker has already stopped and released its locks.
        # Retry only the identical validated document, once. Do not send
        # memory errors into the geometry-repair inference loop.
        yield status("NATIVE_MODEL_MEMORY_RETRY","Renderer stopped safely under memory pressure; waiting to retry the same verified source once.")
    if recover is not None:return (yield from recover(family,revision))
    yield from wait_headroom()
    return (yield from capture(family,revision))

def _release_owned_idle_vision(rt):
    # The caller holds the existing Vision lease and Station CPU admission.
    # Only the manager's own verified child may be stopped. Never signal a
    # process obtained from a PID file, or evict another request's model.
    child=rt.RESIDENT
    if child is None:
        if rt.resident_pid() is not None or rt.READY_FILE.exists() or rt.BAD_FILE.exists():
            raise NativeMemoryPressure("VISION_RESIDENT_OWNER_UNVERIFIED")
        return False
    if child.poll() is not None or rt.resident_pid()!=child.pid:
        raise NativeMemoryPressure("VISION_RESIDENT_OWNER_UNVERIFIED")
    rt.stop_resident()
    if child.poll() is None or rt.RESIDENT is not None or rt.READY_FILE.exists():
        raise NativeMemoryPressure("VISION_RESIDENT_RELEASE_FAILED")
    return True

def capture_native_packet(family,revision):
    if family!="authored":return (yield from _capture_native_packet_once(family,revision))
    import swrlz_vision_runtime as rt
    return (yield from _capture_with_recovery(family,revision,_capture_native_packet_once,lambda:_wait_render_headroom(rt),
        recover=lambda f,r:_capture_native_packet_once(f,r,reclaim_vision=True)))

def _capture_native_packet_once(family,revision,*,reclaim_vision=False):
    """Own one renderer admission; release it before any further inference.

    For native authored assets, preserve resident Vision through a bounded
    Chromium capture. The separate Vision lease prevents the ordinary 3.5 GiB
    idle-eviction branch while Chromium uses transient memory. Keep the
    resident manager's independent 2 GiB emergency stop active, and abort
    native rendering if the host falls below 3 GiB.
    """
    lock=acquire_worker()
    proc=None;vision_rt=None;vision_fd=None
    try:
        if family=="authored":
            import swrlz_vision_runtime as vision_rt
            # CPU admission already belongs to Station. The renderer does not
            # perform Vision inference, but needs to preserve its resident.
            vision_fd=vision_rt.lease(wait=2)
            if vision_fd is None:raise BlockingIOError("VISION_RENDER_LEASE_BUSY")
            if reclaim_vision:
                yield status("NATIVE_MODEL_MEMORY_SERIALIZE","Releasing the verified idle Vision resident for isolated capture; visual review will run after Chromium closes.")
                _release_owned_idle_vision(vision_rt)
                # Keep the lease so the manager cannot reload during capture.
                yield from _wait_render_headroom(vision_rt)
            if vision_rt.available()<int(3*vision_rt.GIB):
                raise NativeMemoryPressure("NATIVE_RENDER_MEMORY_PRESSURE")
        yield status("NATIVE_MODEL_BUILD","Opening the isolated native renderer.")
        if not BROWSER_PYTHON.is_file() or not (HERE/"swrlz_native_worker.py").is_file():
            raise RuntimeError("Native worker installation missing")
        with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err,tempfile.TemporaryFile() as model_input:
            env={k:v for k,v in os.environ.items() if k in ("PATH","HOME","LANG","LC_ALL","XDG_RUNTIME_DIR","TMPDIR")}
            command=[str(BROWSER_PYTHON),str(HERE/"swrlz_native_worker.py"),family]
            if revision is not None:
                model_input.write(revision["raw"]);model_input.seek(0)
                command.append("--revision-stdin")
            proc=subprocess.Popen(command,cwd=str(HERE),stdin=model_input if revision is not None else subprocess.DEVNULL,stdout=out,stderr=err,env=env,start_new_session=True)
            started=time.monotonic();next_report=started+4
            yield status("NATIVE_MODEL_RENDER","Capturing native geometry in wireframe, then rendering finished materials.")
            offset=0;pending=b"";seen=set();last_stage="NATIVE_MODEL_BUILD"
            last_receipt="Renderer process started."
            marks={b"LOCAL_ENTRY_OFFLINE":("NATIVE_MODEL_EDITOR_LOCAL_ENTRY","Entered the native editor using its explicit offline workspace control."),b"LOCAL_ENTRY_NORMAL":("NATIVE_MODEL_EDITOR_LOCAL_ENTRY","Entered the native editor using its explicit local workspace control."),b"WIREFRAME_READY":("NATIVE_MODEL_WIREFRAME_READY","Actual wireframe captured and verified."),b"MATERIAL_UPLOAD":("NATIVE_MODEL_TEXTURE_UPLOAD","Loading the finished UV material maps."),b"MATERIAL_VIEWS":("NATIVE_MODEL_MATERIAL_VIEWS","Capturing four finished material views.")}
            marks[b"MATERIAL_LOAD"]=("NATIVE_MODEL_MATERIAL_LOAD","Loading the textured model and checking each imported part against the source.")
            for view,label in (("FRONT","Front view"),("RIGHT","Side view"),("BACK","Rear view"),("THREE","Three-quarter view")):
                marks[("VIEW_"+view).encode()]=("NATIVE_MODEL_VIEW",label+" captured.")
            marks[b"DETAIL_FRONT"]=("NATIVE_MODEL_VIEW","Face detail captured.")
            marks[b"DETAIL_THREE"]=("NATIVE_MODEL_VIEW","Three-quarter detail captured.")
            while True:
                # pread never changes the child process's shared stderr offset.
                chunk=os.pread(err.fileno(),16384,offset);offset+=len(chunk)
                if chunk:
                    pending+=chunk
                    lines=pending.split(b"\n");pending=lines.pop()[-256:]
                    for line in lines:
                        prefix=b"SWRLZ_NATIVE_STAGE "
                        if line.startswith(prefix) and line[len(prefix):] in marks and line not in seen:
                            seen.add(line)
                            phase,reason=marks[line[len(prefix):]]
                            last_stage=phase
                            last_receipt=reason
                            yield status(phase,reason)
                if proc.poll() is not None and not chunk:break
                # Never keep a renderer alive at the expense of host safety.
                if vision_rt is not None and vision_rt.available()<int(3*vision_rt.GIB):
                    yield status("NATIVE_MODEL_RENDER_REJECTED",
                                 "NATIVE_RENDER_MEMORY_PRESSURE stage="+last_stage+
                                 " availableGiB="+str(round(vision_rt.available()/vision_rt.GIB,3)))
                    raise NativeMemoryPressure("NATIVE_RENDER_MEMORY_PRESSURE")
                now=time.monotonic()
                if now-started>WORKER_DEADLINE:
                    yield status("NATIVE_MODEL_RENDER_REJECTED",
                                 "NATIVE_RENDER_TIMEOUT stage="+last_stage+
                                 " elapsedSec="+str(round(now-started,1)))
                    raise TimeoutError("Native worker deadline")
                if now>=next_report:
                    yield status("NATIVE_MODEL_RENDER",f"Renderer elapsed {round(now-started)} seconds. Last report · {last_receipt}")
                    next_report=now+4
                time.sleep(.25)
            out.seek(0);raw=out.read(MAX_PACKET+1025)
            if proc.returncode!=0:
                code,stage=renderer_failure(raw,proc.returncode,last_stage)
                available=round(vision_rt.available()/vision_rt.GIB,3) if vision_rt is not None else 0
                yield status("NATIVE_MODEL_RENDER_REJECTED",
                             code+" stage="+stage+" availableGiB="+str(available)+startup_failure_details(raw))
                if code=="NATIVE_RENDER_MEMORY_PRESSURE":raise NativeMemoryPressure(code)
                raise RuntimeError(code)
            packet=packet_from_output(raw)
            if not packet.get("wireframeJpeg"):raise ValueError("Native wireframe capture missing")
            if revision is not None:
                if packet["geometry"]!=revision["stats"] or packet["family"]!=family:raise ValueError("Revision renderer returned different geometry")
                if revision["lineage"] is not None:packet["lineage"]=revision["lineage"]
            return packet
    finally:
        stop(proc)
        if vision_fd is not None:vision_rt.release(vision_fd)
        os.close(lock)

def produce(prompt,match,*,revision=None,quality=None):
    family=revision['family'] if revision is not None else supported_family(prompt,match)
    if family is None:
        yield {"type":"DELTA","text":"The connected native worker currently supports cube and sword geometry only. I have not generated an unsupported asset."}
        yield {"type":"COMPLETE"};return
    try:
        packet=yield from capture_native_packet(family,revision)
        if quality is not None and family=="authored" and revision is not None and revision["lineage"] is not None:
            # Explicit continuation is a new user-directed revision, not an
            # autonomous promotion. Retain the actual review on this version;
            # it must never inherit the earlier packet's visual approval.
            review,_=yield from quality(packet,allow_repair=False)
            packet["qualityReview"]=review
            packet["visualReview"]="vision-"+review["verdict"]
        if quality is not None and family=="authored" and revision is not None and revision["lineage"] is None:
            # The candidate is unpublished scratch geometry. Never edit a saved
            # model or emit its artifact before this bounded quality pass.
            review,replacement=yield from quality(packet)
            if replacement is not None:
                try:
                    yield status("NATIVE_MODEL_CORRECTED_RENDER","Rendering the validated corrected candidate.")
                    improved=yield from capture_native_packet(family,replacement)
                    packet=improved
                    review["correction"]="captured"
                except Exception:
                    review["correction"]="failed-kept-initial"
                    yield status("NATIVE_MODEL_VISION_REPAIR_SKIPPED","Refinement could not be rendered; keeping the initial verified draft.")
            packet["qualityReview"]=review
            packet["visualReview"]="vision-"+review["verdict"]
        if revision is not None:_attach_profile(packet,revision.get("referenceProfile"))
        g=packet["geometry"]
        if len(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())>MAX_PACKET:raise ValueError("Native packet budget")
        yield status("NATIVE_MODEL_READY","Native source, wireframe and four material captures verified; "+str(g["parts"])+" editable parts.")
        summary=f"I rendered {g['parts']} editable parts in §E. The JSON and four views are ready."
        if revision is not None and revision["lineage"] is not None:
            info=revision["lineage"]
            summary=f"**Revision {info['revision']}** · "+change_summary(info)+" Earlier versions remain in this chat."
        q=packet.get("qualityReview")
        if q:
            if q.get("correction")=="captured":summary+=" The revised render still needs visual review."
            elif q.get("verdict")=="revise":summary+=" Review focus · "+review_focus(q)+"."
            elif q.get("verdict")=="acceptable":summary+=" This version passed visual review."
            else:summary+=" Visual review was unavailable."
        yield {"type":"DELTA","text":summary}
        # Persist the exact data in the existing owner-scoped chat message.
        # Chunk transport; the client does not render partial packet text.
        body=PACKET_START+json.dumps(packet,ensure_ascii=False,separators=(",",":"))+PACKET_END
        for i in range(0,len(body),24576):
            yield {"type":"DELTA","text":body[i:i+24576]}
        yield {"type":"COMPLETE"}
    except BlockingIOError:
        yield status("NATIVE_MODEL_BUSY","The bounded native renderer is processing another request.")
        yield {"type":"DELTA","text":"The native renderer is currently busy. No new model has been generated."}
        yield {"type":"COMPLETE"}
    except Exception:
        yield status("NATIVE_MODEL_FAILED","Native production did not return a verified model and preview.")
        yield {"type":"DELTA","text":"Native production failed before a verified artifact could be delivered. No successful render is claimed."}
        yield {"type":"COMPLETE"}


# Phase-one text-driven refinement uses the SAME isolated renderer and Vision
# callback as the existing first pass. Checkpoint publication is immutable and
# always follows actual rendering and review (never a synthetic image).
REVIEW_BATCH=4
MAX_AUTONOMOUS_REFINE_SECONDS=3600

class RefinementBudgetExpired(TimeoutError):
    """Stop between expensive stages without discarding a saved checkpoint."""

def require_refinement_time(deadline):
    if time.monotonic()>=deadline:raise RefinementBudgetExpired("AUTONOMOUS_REFINEMENT_BUDGET")

def display_part(k):
    s=re.sub(r"[^a-zA-Z0-9 ]+"," ",str(k)[:40]).strip()
    if s=="gorget rim":return "scarf"
    if s=="gorget fur":return "fur collar"
    if s=="torso cuirass":return "breastplate"
    if s=="heart gem":return "chest gem"
    name,_,side=s.rpartition(" ")
    if name and side in ("left","right"):
        return side+" "+{"mantle":"cape panel","panel":"hip panel"}.get(name,name)
    return s or "component"

def part_names(ids):
    if len(ids)==2 and set(ids)=={"mantle-left","mantle-right"}:return "both cape panels"
    return ", ".join(display_part(k) for k in ids[:4])+(f" and {len(ids)-4} more" if len(ids)>4 else "")

# Treat user input, image text and Vision feedback as untrusted data. Report
# only recognized topics in mention order. Never quote a prompt or assert
# that a proposed edit has been made until we have measured the actual diff.
_TOPICS=frozenset("""
head hair scalp ponytail braid braids neck throat jaw chin skull ear ears cheek cheeks
face eyes eye eyebrows brows nose mouth lips expression mask hood helm helmet
arm arms elbow elbows forearm forearms wrist wrists shoulder shoulders biceps triceps
hand hands palm fingers finger thumb torso body chest ribcage waist hip hips back abdomen
leg legs knee knees thigh thighs calf calves ankles ankle foot feet toes
armor armour breastplate cuirass plates pauldrons boots greaves bracers gauntlets
cape cloak scarf mantle skirt belt tabard fabric leather trim seams fur cloth clothing
blade blades grip guard hilt pommel weapon weapons sword shield bow staff handle
orb crystal gem base ring shaft edge tip spikes wings horns tail paws joints
paw hocks coat muzzle antlers hooves mane whiskers ruff stripes spots markings snout
silhouette shape detail details symmetry anatomy scale proportions placement alignment
connections attachment overlap clipping gap gaps spacing position width height depth
colors color palette texture textures materials material shading finish lighting taper
""".split())
_ISSUES={"disconnected":"connections","floating":"placement","detached":"attachment",
         "connect":"connections","attach":"attachment","misaligned":"alignment",
         "overlapping":"overlap","intersecting":"overlap","wider":"width","smaller":"scale",
         "larger":"scale","taller":"height","proportion":"proportions",
         "colour":"color","colours":"colors","armour":"armor","facial":"face"}

def edit_focus(text):
    if not isinstance(text,str):return ""
    terms=[]
    for word in re.findall(r"\b[a-z]+\b",text[:1000].lower().replace("_"," ")):
        topic=_ISSUES.get(word,word)
        if topic in _TOPICS and topic not in terms:
            terms.append(topic)
            if len(terms)==4:break
    return ", ".join(terms)

def review_focus(review):
    focus=edit_focus(review.get("feedback"))
    if not focus and isinstance(review.get("defects"),list):
        focus=next((v for v in map(edit_focus,review["defects"][:4]) if v),"")
    return focus or "the reviewed geometry"

def source_label(packet):
    for field,key,label in (("checkpoint","number","checkpoint"),("lineage","revision","revision")):
        source=packet.get(field)
        n=source.get(key) if isinstance(source,dict) else None
        if type(n) is int and 1<=n<=10000:return f"{label} {n}"
    return "the saved model"

def change_summary(info):
    """Summarize the actual validated diff, never the model's proposed edits."""
    rows=[]
    for key,label in (("changedPartIds","Updated"),("addedPartIds","Added"),("removedPartIds","Removed")):
        ids=info.get(key,[])
        if ids:
            rows.append(label+" "+part_names(ids)+".")
    if not rows:return "Rendered the same geometry again."
    if info.get("preservedParts"):
        n=info["preservedParts"]
        rows.append(f"{n} "+("part stayed" if n==1 else "parts stayed")+" unchanged.")
    return " ".join(rows)


def _checkpoint_packet_events(packet,number,max_checkpoints):
    g=packet["geometry"]
    if len(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())>MAX_PACKET:
        raise ValueError("Native checkpoint packet budget")
    quality=packet.get("qualityReview") or {}
    verdict=quality.get("verdict","unavailable")
    # A rendered draft must not claim that visual analysis completed.
    reviewed=(verdict in ("revise","acceptable") and bool(packet.get("wireframeSha256"))
              and quality.get("reviewedWireframeSha256")==packet.get("wireframeSha256"))
    review_label="render and Vision analysis" if reviewed else "render (Vision review not verified)"
    restored=packet["checkpoint"].get("resumed")
    heading=f"Restored checkpoint {number}" if restored else f"Checkpoint {number}"
    yield status("NATIVE_MODEL_CHECKPOINT",
        f"{heading} · {review_label} · {g['parts']} parts, {g['triangles']:,} triangles. "+
        ("Review focus · "+review_focus(quality)+"." if reviewed and verdict=="revise" else
         "Passed visual review." if reviewed else ""))
    info=packet.get("lineage")
    detail=("No edits yet." if restored else change_summary(info) if info else
            f"{g['parts']} editable parts with four native §E views.")
    verdict_text=("Visual review unavailable." if not reviewed else
                  "Passed visual review." if verdict=="acceptable" else "Review focus · "+review_focus(quality)+".")
    prose=f"**{heading}** · {detail} {verdict_text}\n\n"
    yield {"type":"DELTA","text":prose}
    body=PACKET_START+json.dumps(packet,ensure_ascii=False,separators=(",",":"))+PACKET_END
    for i in range(0,len(body),24576):
        yield {"type":"DELTA","text":body[i:i+24576]}

def refinement_improved(review,comparison,baseline,candidate):
    """A changed mesh is not evidence of an improved mesh."""
    return (review.get("verdict") in ("revise","acceptable")
            and review.get("reviewedWireframeSha256")==candidate.get("wireframeSha256")
            and baseline.get("previewSha256")!=candidate.get("previewSha256")
            and comparison.get("comparison")=="improved"
            and comparison.get("baselinePreviewSha256")==baseline.get("previewSha256")
            and comparison.get("candidatePreviewSha256")==candidate.get("previewSha256")
            and bool(baseline.get("previewSha256")) and bool(candidate.get("previewSha256")))

def _review_targets(review):
    """Priority first, then every distinct defect in its original order."""
    defects=review.get("defects")
    notes=[review.get("feedback")]+(defects[:4] if isinstance(defects,list) else [])
    return list(dict.fromkeys(note.strip()[:220] for note in notes
                              if isinstance(note,str) and note.strip())) or [""]

def _queued_animal_edit(packet,direction):
    """A bounded user edit is a separate exact revision of the saved checkpoint.
    Never inherit visual approval or bypass comparison for autonomous repairs.
    """
    from native_animal_edit_v1 import edit,edit_hint,is_animal
    if not edit_hint(direction):return False
    from native_revision_v1 import source_document
    try:old=source_document(packet)
    except (KeyError,ValueError,AssertionError,TypeError,OSError):return False
    if not is_animal(old):return False
    new,note=edit(direction,old)
    if new is None:
        if not note:return False
        yield status("NATIVE_MODEL_STEERING","Kept the saved animal. "+note)
        yield {"type":"DELTA","text":note}
        yield {"type":"COMPLETE"}
    else:
        from native_authoring_job_v1 import _animal_revision
        yield status("NATIVE_MODEL_STEERING","Applying your queued change as a separate revision. "+note)
        yield from _animal_revision(direction,packet,old,new,note)
    return True


def produce_autonomous(prompt,revision,quality,request_id="",thread_id="",resume_packet=None,reference_guided=False,*,
                       recheck_resume=False,requested_change=""):
    """Publish only independently reviewed, non-regressing checkpoints.

    Candidate captures are disposable until Vision verifies improvement against
    the last retained render. Stop/pause remain request-owned safe boundaries.
    """
    if (not callable(quality) or revision.get("family")!="authored" or revision.get("lineage") is not None
            or (recheck_resume and (not isinstance(resume_packet,dict) or resume_packet.get("family")!="authored"))):
        raise ValueError("AUTONOMOUS_SCOPE_INVALID")
    from native_job_controls_v1 import checkpoint_control,job_finished
    def inspect(packet):
        try:
            result=(yield from quality(packet,allow_repair=False))[0]
            if (recheck_resume and result.get("verdict")!="unavailable" and
                    (result.get("verdict") not in ("acceptable","revise") or
                     result.get("reviewedWireframeSha256")!=packet.get("wireframeSha256"))):
                raise ValueError("REVIEW_SOURCE_MISMATCH")
            return result
        except Exception:
            yield status("NATIVE_MODEL_VISION_UNAVAILABLE","Quality review failed; retaining unreviewed geometry.")
            return {"verdict":"unavailable","feedback":"","correction":"not-applied","reason":"INSPECTION_EXCEPTION"}
    try:
        try:
            if resume_packet is not None:
                import copy
                from native_revision_v1 import source_document
                source_document(resume_packet)
                packet=copy.deepcopy(resume_packet)
                if recheck_resume:
                    # A direct edit can have fresh pixels but no current critique.
                    # Verify both stored images and source before asking Vision.
                    for key in ("qualityReview","visualReview"):
                        packet.pop(key,None)
                    packet=packet_from_output(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())
                    if not packet.get("wireframeJpeg"):raise ValueError("MISSING_RESUME_WIREFRAME")
                    yield status("NATIVE_MODEL_RESUME","Restored "+source_label(packet)+". Rechecking the saved wireframe and material views before proposing edits.")
                else:
                    yield status("NATIVE_MODEL_RESUME","Restored "+source_label(packet)+". Review focus · "+review_focus(packet["qualityReview"])+".")
            else:
                packet=yield from capture_native_packet("authored",revision)
                _attach_profile(packet,revision.get("referenceProfile"))
        except Exception:
            if resume_packet is not None:
                yield status("NATIVE_MODEL_FAILED","Could not verify the saved checkpoint.")
                yield {"type":"DELTA","text":"I could not verify the saved model and its captures. I left the earlier version unchanged."}
            else:
                yield status("NATIVE_MODEL_FAILED","Initial native render did not produce verified geometry.")
                yield {"type":"DELTA","text":"Native rendering failed before a verified checkpoint. No render is claimed."}
            yield {"type":"COMPLETE"}
            return
        review=(dict(packet["qualityReview"]) if resume_packet is not None and not recheck_resume else (yield from inspect(packet)))
        start_number=(packet.get("checkpoint") or {}).get("number",1) if resume_packet is not None else 1
        if type(start_number) is not int or not 1<=start_number<=10000:start_number=1
        number=start_number
        halted=False
        while not halted:
            restored=resume_packet is not None and number==start_number
            request=requested_change.strip()[:600] if restored and isinstance(requested_change,str) else ""
            max_checkpoints=number
            packet["qualityReview"]=review
            packet["visualReview"]="vision-"+review["verdict"]
            packet["checkpoint"]={"number":number,"maxCheckpoints":max_checkpoints,"continuous":True,"resumed":restored,
                "requestId":request_id if isinstance(request_id,str) else "",
                "threadId":thread_id if isinstance(thread_id,str) else "",
                "state":("accepted" if review["verdict"]=="acceptable" else
                         "refining" if review["verdict"]=="revise" else "needs-refinement"),
                "refinementPending":review["verdict"]!="acceptable",
                "sourceSha256":packet["geometry"]["sha256"]}
            yield status("NATIVE_MODEL_READY","Native source, wireframe, and four material captures verified; checkpoint "+str(number)+".")
            yield from _checkpoint_packet_events(packet,number,max_checkpoints)
            decision=checkpoint_control(request_id,thread_id)
            if decision["mode"] in ("pause_next","stop_next"):
                yield status("NATIVE_MODEL_PAUSED" if decision["mode"]=="pause_next" else "NATIVE_MODEL_STOPPED",
                             "Completed checkpoint "+str(number)+" saved with feedback; subsequent revisions halted.")
                break
            steering="\n".join(decision.get("steer",[]))[:1000]
            if steering and not request and (yield from _queued_animal_edit(packet,steering)):return
            if review["verdict"]=="acceptable" and not request:
                if steering:yield status("NATIVE_MODEL_STEERING","The checkpoint passed review before another edit. Queued changes have not been applied.")
                yield status("NATIVE_MODEL_QUALITY_ACCEPTED","The retained rendered checkpoint passed Vision inspection.")
                break
            if steering:yield status("NATIVE_MODEL_STEERING","Received directions for the next proposal · "+(edit_focus(steering) or "your queued changes")+".")
            attempts=target_index=unavailable=0
            retry_hint=""
            tried=set()
            while not halted:
                if (attempts and attempts%REVIEW_BATCH==0) or review["verdict"]=="unavailable":
                    wait=min(60,2**min(6,1+attempts//REVIEW_BATCH+unavailable))
                    why="Review unavailable." if review["verdict"]!="revise" else "Review focus · "+review_focus(review)+"."
                    yield status("NATIVE_MODEL_RETRY",f"Keeping checkpoint {number}. {why} Rechecking the saved render in {wait} seconds.")
                    for elapsed in range(wait):
                        time.sleep(1)
                        remaining=wait-elapsed-1
                        if remaining and (elapsed+1)%10==0:
                            yield status("NATIVE_MODEL_RETRY_WAIT",f"Waiting {remaining} more seconds before rechecking checkpoint {number}.")
                        decision=checkpoint_control(request_id,thread_id)
                        if decision["mode"] in ("pause_next","stop_next"):
                            halted=True
                            yield status("NATIVE_MODEL_PAUSED" if decision["mode"]=="pause_next" else "NATIVE_MODEL_STOPPED","Saved checkpoint retained.")
                            break
                        if decision.get("steer"):
                            steering=(steering+"\n"+"\n".join(decision["steer"])).strip()[-800:]
                            if not request and (yield from _queued_animal_edit(packet,steering)):return
                    if halted:break
                    review=yield from inspect(packet)
                    if review["verdict"]=="acceptable":
                        packet["qualityReview"]=review
                        packet["visualReview"]="vision-acceptable"
                        packet["checkpoint"].update(state="accepted",refinementPending=False)
                        yield {"type":"DELTA","text":"The retained checkpoint passed reinspection. Its geometry is unchanged.\n\n"}
                        if not request or attempts:
                            yield status("NATIVE_MODEL_QUALITY_ACCEPTED","The retained render passed reinspection.")
                            halted=True
                            break
                        continue
                    if review["verdict"]!="revise":
                        unavailable+=1
                        continue
                    unavailable=0
                    if _review_targets(review)!=_review_targets(packet["qualityReview"]):
                        target_index=0
                    packet["qualityReview"]=review
                    packet["visualReview"]="vision-revise"
                    packet["checkpoint"].update(state="refining",refinementPending=True)
                    retry_hint="Reassess the visible defects from a different angle."
                attempts+=1
                deadline=time.monotonic()+MAX_AUTONOMOUS_REFINE_SECONDS
                directed=review["verdict"]=="acceptable" and bool(request)
                if directed:
                    # A user-directed proposal does not alter the verdict on A.
                    proposal={"verdict":"revise","attempt":attempts,"feedback":request[:220],
                              "defects":[],"requestedChange":True}
                    focus="Requested change · "+(edit_focus(request) or "your modeling instructions")
                else:
                    targets=_review_targets(review)
                    proposal=dict(review,attempt=attempts,feedback=targets[target_index%len(targets)])
                    target_index+=1
                    focus="Review focus · "+review_focus(proposal)
                directions=steering if directed else (request+"\n"+steering).strip()
                scope=(" Your directions · "+(edit_focus(directions) or "queued changes")+".") if directions else ""
                yield status("NATIVE_MODEL_RETRY",f"Checkpoint {number}, attempt {attempts}. {focus}."+scope)
                replacement=fingerprint=None
                try:
                    _,replacement=yield from quality(packet,allow_repair=True,review_override=proposal,steering=(steering+"\n"+retry_hint)[:1000])
                    require_refinement_time(deadline)
                    if replacement is None:raise ValueError("NO_VALID_CORRECTION")
                    fingerprint=replacement.get("stats",{}).get("sha256")
                    if fingerprint:
                        if fingerprint in tried or fingerprint==packet["geometry"]["sha256"]:raise ValueError("DUPLICATE_CANDIDATE")
                        if len(tried)>=128:tried.clear()
                        tried.add(fingerprint)
                    yield status("NATIVE_MODEL_AUTONOMOUS_CONTINUE",f"Rendering a candidate for checkpoint {number}. {focus}.")
                    latest=yield from capture_native_packet("authored",replacement)
                    require_refinement_time(deadline)
                    if latest["geometry"]["sha256"]==packet["geometry"]["sha256"]:raise ValueError("AUTO_REFINEMENT_NO_PROGRESS")
                    from native_revision_v1 import source_document,digest
                    before={p["id"]:digest(p) for p in source_document(packet)["parts"]}
                    after={p["id"]:digest(p) for p in source_document(latest)["parts"]}
                    removed=sorted(before.keys()-after.keys())
                    if removed:raise ValueError("AUTONOMOUS_REMOVED_EXISTING_PART")
                    changed=sorted(k for k in before.keys()&after.keys() if before[k]!=after[k])
                    added=sorted(after.keys()-before.keys())
                    if not changed and not added:raise ValueError("AUTONOMOUS_NO_GEOMETRY_EDIT")
                    diff={"changedPartIds":changed,"addedPartIds":added,"removedPartIds":removed,
                          "preservedParts":len(before)-len(changed)}
                    yield status("NATIVE_MODEL_CANDIDATE_DIFF","Candidate only · "+change_summary(diff))
                    yield status("NATIVE_MODEL_CORRECTED_RENDER",f"Candidate captured. Checking it before replacing checkpoint {number}.")
                    candidate_review=yield from inspect(latest)
                    require_refinement_time(deadline)
                    if candidate_review.get("verdict")=="unavailable":raise ValueError("CANDIDATE_REVIEW_UNAVAILABLE")
                    comparison,_=yield from quality(latest,allow_repair=False,comparison_baseline=packet)
                    require_refinement_time(deadline)
                    if (directed and candidate_review.get("verdict")!="acceptable") or not refinement_improved(candidate_review,comparison,packet,latest):
                        outcome={"unchanged":"No visible improvement","regressed":"The candidate looked worse",
                                 "uncertain":"The comparison was inconclusive"}.get(comparison.get("comparison"),"Improvement could not be verified")
                        yield status("NATIVE_MODEL_COMPARISON_RESULT",f"{outcome}. Keeping checkpoint {number}.")
                        retry_hint="Previous attempt did not improve the retained geometry. "+str(comparison.get("feedback",""))[:220]+" Try a different minimal correction."
                        raise ValueError("CANDIDATE_NOT_IMPROVED")
                    yield status("NATIVE_MODEL_COMPARISON_RESULT",f"Visual comparison found an improvement over checkpoint {number}. Checking the delivery size.")
                    latest["lineage"]={"revision":packet.get("lineage",{}).get("revision",number)+1,"parentSha256":packet["geometry"]["sha256"],
                        "operation":{"op":"vision-guided-targeted-revision"},**diff}
                    _attach_profile(latest,saved_profile(packet))
                    latest["comparisonReview"]=comparison
                    # Do not promote a packet that cannot be delivered with receipts.
                    latest["qualityReview"]=candidate_review
                    if len(json.dumps(latest,ensure_ascii=False,separators=(",",":")).encode())>MAX_PACKET-1024:
                        raise ValueError("CHECKPOINT_PACKET_BUDGET")
                    packet,review=latest,candidate_review
                    number+=1

                    break
                except Exception as exc:
                    if isinstance(exc,RefinementBudgetExpired) or str(exc)=="CANDIDATE_REVIEW_UNAVAILABLE":
                        tried.discard(fingerprint if replacement else None)
                    if isinstance(exc,RefinementBudgetExpired):
                        yield status("NATIVE_MODEL_REFINEMENT_BUDGET","Attempt expired. Retrying from the verified model.")
                    reason=str(exc)
                    if reason not in ("DUPLICATE_CANDIDATE","NO_VALID_CORRECTION","CANDIDATE_NOT_IMPROVED","CANDIDATE_REVIEW_UNAVAILABLE","AUTO_REFINEMENT_NO_PROGRESS","CHECKPOINT_PACKET_BUDGET"):
                        reason="VALIDATION_OR_SERVICE_FAILURE"
                    if reason!="CANDIDATE_NOT_IMPROVED":retry_hint="Try a different targeted edit. Previous result "+reason
                    why={"DUPLICATE_CANDIDATE":"repeated geometry","NO_VALID_CORRECTION":"no valid edit",
                         "CANDIDATE_NOT_IMPROVED":"improvement unverified","CANDIDATE_REVIEW_UNAVAILABLE":"visual review unavailable",
                         "AUTO_REFINEMENT_NO_PROGRESS":"unchanged geometry","CHECKPOINT_PACKET_BUDGET":"delivery size exceeded",
                         "VALIDATION_OR_SERVICE_FAILURE":"validation or service failure"}[reason]
                    yield status("NATIVE_MODEL_REGRESSION_REJECTED",f"Correction {attempts} rejected ({why}). Keeping checkpoint {number}.")
                    decision=checkpoint_control(request_id,thread_id)
                    if decision["mode"] in ("pause_next","stop_next"):
                        yield status("NATIVE_MODEL_PAUSED" if decision["mode"]=="pause_next" else "NATIVE_MODEL_STOPPED",
                                     "Retained checkpoint "+str(number)+" remains available; revision halted.")
                        halted=True
                        break
                    extra="\n".join(decision.get("steer",[]))
                    if extra:
                        steering=(steering+"\n"+extra)[-1000:]
                        if not request and (yield from _queued_animal_edit(packet,steering)):return
                    elif directed:
                        # Once the saved model passed, a rejected discretionary
                        # change must not become a loop of speculative retries.
                        halted=True
                        break
    finally:
        job_finished(request_id,thread_id)
    yield {"type":"COMPLETE"}


def revise_events(prompt,prior):
    """Only invoked with the previous packet from Station's owner-scoped thread."""
    try:
        from native_revision_v1 import prepare
        if prior.get("invalidPrior"):raise ValueError("PRIOR_ARTIFACT_INCOMPLETE")
        family=prior["family"]
        if family not in ("cube","sword"):raise ValueError("UNSUPPORTED_FAMILY")
        raw,stats,lineage=prepare(prior,prompt)
    except (ValueError,KeyError,TypeError,AssertionError,OSError):
        yield {"type":"DELTA","text":"I preserved the previous model. This revision worker currently supports widening sword blades, recoloring a named component group, or rendering the same model again. I did not generate a replacement."}
        yield {"type":"COMPLETE"}
        return
    edit=lineage["operation"]
    action=("Widening both blades by "+format((edit["factor"]-1)*100,"g")+"%" if edit["op"]=="blade_width" else
            "Recoloring the "+edit["group"].lower()+" to "+edit["color"] if edit["op"]=="color" else "Rendering the same geometry")
    yield status("NATIVE_MODEL_REVISION",action+" from "+source_label(prior)+".")
    if lineage["changedPartIds"]:yield status("NATIVE_MODEL_DIFF",change_summary(lineage))
    yield {"type":"DELTA","text":"I am continuing from the previous native model, not starting over.\n\n"}
    yield from produce(prompt,{},revision={"family":family,"raw":raw,"stats":stats,"lineage":lineage})

def strip_previous_packet(value):
    if not isinstance(value,str):return value
    # An autonomous response can contain several immutable render packets.
    # The local model's next inference turn must not ingest any of their base64.
    for _ in range(64):
        start=value.find(PACKET_START)
        if start<0:break
        end=value.find(PACKET_END,start+len(PACKET_START))
        if end<0:break
        value=value[:start]+"\n[Native model and render attached to this earlier message.]"+value[end+len(PACKET_END):]
    return value

def clean_history(payload):
    # Keep immutable persisted messages unchanged; remove binary payload only
    # from the local inference copy of previous assistant messages.
    h=payload.get("history")
    if not isinstance(h,list):return
    next_history=[]
    changed=False
    for item in h:
        if isinstance(item,dict) and item.get("role")=="assistant":
            copy=dict(item)
            for key in ("text","content"):
                if key in copy:
                    after=strip_previous_packet(copy[key])
                    if after!=copy[key]:copy[key]=after;changed=True
            next_history.append(copy)
        else:next_history.append(item)
    if changed:payload["history"]=next_history

if __name__=="__main__":
    assert supported_family("Create a native §E cube model",{"asset":"Create a native §E cube"})=="cube"
    assert supported_family("Create an original legendary weapon called Eclipse Sovereign",{"asset":"Create an original legendary weapon"})=="sword"
    assert not supported_family("Create a native §E model of a bear",{"asset":"Create a native §E model"})
    p={"history":[{"role":"assistant","text":"hello"+PACKET_START+"{}"+PACKET_END},{"role":"user","text":PACKET_START+"{}"+PACKET_END}]}
    before=p["history"][0]
    clean_history(p)
    assert "attached" in p["history"][0]["text"] and "{}" in p["history"][1]["text"] and "{}" in before["text"]
    baseline={"previewSha256":"a"*64}
    candidate={"previewSha256":"b"*64,"wireframeSha256":"c"*64}
    review={"verdict":"revise","reviewedWireframeSha256":"c"*64}
    comparison={"comparison":"improved","baselinePreviewSha256":"a"*64,"candidatePreviewSha256":"b"*64}
    assert refinement_improved(review,comparison,baseline,candidate)
    for verdict in ("unchanged","regressed","uncertain"):
        assert not refinement_improved(review,{**comparison,"comparison":verdict},baseline,candidate)
    assert not refinement_improved({**review,"verdict":"unavailable"},comparison,baseline,candidate)
    assert not refinement_improved(review,{**comparison,"candidatePreviewSha256":"d"*64},baseline,candidate)
    assert not refinement_improved({**review,"reviewedWireframeSha256":"d"*64},comparison,baseline,candidate)
    # Deterministic capacity and retry fixtures; no browser, RAM allocation,
    # process termination or production resident needed.
    from types import SimpleNamespace
    def drain(iterator):
        events=[]
        try:
            while True:events.append(next(iterator))
        except StopIteration as done:return events,done.value
    now=[0]
    samples=iter([3,3.6,3.4,3.6,3.6,3.6])
    fake=SimpleNamespace(GIB=1024,available=lambda:int(next(samples)*1024))
    events,_=drain(_wait_render_headroom(fake,clock=lambda:now[0],sleep=lambda seconds:now.__setitem__(0,now[0]+seconds)))
    assert now[0]==5 and events[0]["phase"]=="NATIVE_MODEL_MEMORY_WAIT"
    now[0]=0
    fake.available=lambda:2*fake.GIB
    try:drain(_wait_render_headroom(fake,clock=lambda:now[0],sleep=lambda seconds:now.__setitem__(0,now[0]+seconds)))
    except NativeMemoryPressure:assert now[0]==30
    else:raise AssertionError("Capacity wait did not fail closed")
    calls=[];waits=[];revision={"raw":b"immutable"}
    def waiting():
        waits.append(True)
        yield status("NATIVE_MODEL_MEMORY_WAIT","fixture")
    def capture(family,source):
        assert source is revision
        calls.append(family)
        if len(calls)==1:raise NativeMemoryPressure("NATIVE_RENDER_MEMORY_PRESSURE")
        yield status("NATIVE_MODEL_RENDER","fixture")
        return {"verified":True}
    events,result=drain(_capture_with_recovery("authored",revision,capture,waiting))
    assert result=={"verified":True} and len(calls)==len(waits)==2
    assert sum(e["phase"]=="NATIVE_MODEL_MEMORY_RETRY" for e in events)==1
    for error,expected in ((NativeMemoryPressure("NATIVE_RENDER_MEMORY_PRESSURE"),2),(ValueError("INVALID_GEOMETRY"),1)):
        calls.clear();waits.clear()
        def rejected(family,source):
            calls.append(source)
            if False:yield
            raise error
        try:drain(_capture_with_recovery("authored",revision,rejected,waiting))
        except (MemoryError,ValueError) as exc:assert exc is error and len(calls)==expected
        else:raise AssertionError("Unverified packet accepted")
    from unittest.mock import Mock
    child=Mock(pid=123)
    child.poll.return_value=None
    rt=SimpleNamespace(RESIDENT=child,resident_pid=lambda:123,READY_FILE=Mock(),BAD_FILE=Mock())
    rt.READY_FILE.exists.return_value=True
    rt.BAD_FILE.exists.return_value=False
    def release_owned():
        child.poll.return_value=0
        rt.RESIDENT=None
        rt.READY_FILE.exists.return_value=False
    rt.stop_resident=Mock(side_effect=release_owned)
    assert _release_owned_idle_vision(rt) is True
    rt.stop_resident.assert_called_once()
    rt.resident_pid=lambda:None
    assert _release_owned_idle_vision(rt) is False
    rt.READY_FILE.exists.return_value=True
    try:_release_owned_idle_vision(rt)
    except NativeMemoryPressure:pass
    else:raise AssertionError("Unowned resident released")
    rt.stop_resident.assert_called_once()
    calls.clear();waits.clear()
    def fallback(family,source):
        assert source is revision
        calls.append("serialized")
        yield status("NATIVE_MODEL_MEMORY_SERIALIZE","fixture")
        return {"verified":True}
    events,result=drain(_capture_with_recovery("authored",revision,capture,waiting,recover=fallback))
    assert calls==["authored","serialized"] and result=={"verified":True}
    print("SWRLZ_NATIVE_MEMORY_RECOVERY_FIXTURES_OK")
    # Exercise the actual autonomous generator when planning consumes the
    # remaining budget: a second capture must never be started.
    import sys
    from unittest.mock import patch
    from native_job_controls_v1 import job_finished as clean_control
    now[0]=0
    captures=[]
    saved={"geometry":{"parts":1,"vertices":8,"triangles":12,"sha256":"a"*64},"wireframeSha256":"b"*64,"previewSha256":"c"*64}
    def budget_capture(family,source):
        captures.append(source)
        yield status("NATIVE_MODEL_RENDER","fixture")
        return dict(saved)
    def budget_quality(packet,allow_repair=True,**kwargs):
        yield status("NATIVE_MODEL_VISION_REVIEW","fixture")
        if allow_repair:
            now[0]=MAX_AUTONOMOUS_REFINE_SECONDS+1
            return {},{"raw":b"candidate"}
        return {"verdict":"revise","feedback":"fixture"},None
    try:
        with patch.object(time,"monotonic",side_effect=lambda:now[0]),patch.object(sys.modules[__name__],"capture_native_packet",budget_capture):
            stream=produce_autonomous("fixture",{"family":"authored","lineage":None},budget_quality,"qa-budget","qa-thread")
            ev=[]
            for e in stream:
                ev.append(e)
                if e.get("phase")=="NATIVE_MODEL_REGRESSION_REJECTED":
                    from native_job_controls_v1 import set_control
                    set_control("qa-budget","qa-thread","stop_next")
        phases=[e.get("phase") for e in ev]
        assert len(captures)==1 and phases.count("NATIVE_MODEL_CHECKPOINT")==1
        assert "NATIVE_MODEL_REFINEMENT_BUDGET" in phases and "NATIVE_MODEL_STOPPED" in phases
        assert ev[-1]["type"]=="COMPLETE"
    finally:clean_control("qa-budget","qa-thread")
    print("SWRLZ_NATIVE_REFINEMENT_BUDGET_FIXTURE_OK")
    print("SWRLZ_NATIVE_JOB_FIXTURES_OK")
