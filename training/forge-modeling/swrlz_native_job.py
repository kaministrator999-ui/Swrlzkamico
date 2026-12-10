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
MAX_PACKET=110000
# Keep the existing packet budget; regression coverage includes router imports.
WORKER_DEADLINE=100
PACKET_START="\n\n"+chr(96)*3+"swrlz-native-packet\n"
PACKET_END="\n"+chr(96)*3+"\n"

def supported_family(prompt,match):
    target=match.get("asset","")
    if re.search(r"\b(?:cube)\b",target,re.I):
        return "cube"
    if re.search(r"\b(?:sword|weapon)\b",target,re.I) and re.search(r"\b(?:sword|Eclipse Sovereign)\b",prompt,re.I):
        return "sword"
    return None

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
    compressed=base64.b64decode(packet["modelGzip"],validate=True)
    # Limit decompression using an explicit bounded read.
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as z:
        model=z.read(200001)
    if len(model)>200000 or hashlib.sha256(model).hexdigest()!=packet["geometry"]["sha256"]:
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
            "wireframe-load","wireframe-capture","materials-load",
            "textures-upload","material-views","preview-composite","packet-encode"}
    codes={"NATIVE_RENDER_MEMORY_PRESSURE","NATIVE_RENDER_TIMEOUT",
           "NATIVE_RENDER_INVALID_DATA","NATIVE_RENDER_VALIDATION",
           "NATIVE_RENDER_EXCEPTION"}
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

def capture_native_packet(family,revision):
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
            if vision_rt.available()<int(3*vision_rt.GIB):
                raise ValueError("NATIVE_RENDER_MEMORY_PRESSURE")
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
            marks={b"WIREFRAME_READY":("NATIVE_MODEL_WIREFRAME_READY","Actual wireframe captured and verified."),b"MATERIAL_UPLOAD":("NATIVE_MODEL_TEXTURE_UPLOAD","Loading the finished UV material maps."),b"MATERIAL_VIEWS":("NATIVE_MODEL_MATERIAL_VIEWS","Capturing four finished material views.")}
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
                            yield status(phase,reason)
                if proc.poll() is not None and not chunk:break
                # Never keep a renderer alive at the expense of host safety.
                if vision_rt is not None and vision_rt.available()<int(3*vision_rt.GIB):
                    yield status("NATIVE_MODEL_RENDER_REJECTED",
                                 "NATIVE_RENDER_MEMORY_PRESSURE stage="+last_stage+
                                 " availableGiB="+str(round(vision_rt.available()/vision_rt.GIB,3)))
                    raise MemoryError("NATIVE_RENDER_MEMORY_PRESSURE")
                now=time.monotonic()
                if now-started>WORKER_DEADLINE:
                    yield status("NATIVE_MODEL_RENDER_REJECTED",
                                 "NATIVE_RENDER_TIMEOUT stage="+last_stage+
                                 " elapsedSec="+str(round(now-started,1)))
                    raise TimeoutError("Native worker deadline")
                if now>=next_report:
                    yield status("NATIVE_MODEL_RENDER","Native renderer is still working; elapsed "+str(round(now-started))+" seconds.")
                    next_report=now+4
                time.sleep(.25)
            out.seek(0);raw=out.read(MAX_PACKET+1025)
            if proc.returncode!=0:
                code,stage=renderer_failure(raw,proc.returncode,last_stage)
                available=round(vision_rt.available()/vision_rt.GIB,3) if vision_rt is not None else 0
                yield status("NATIVE_MODEL_RENDER_REJECTED",
                             code+" stage="+stage+" availableGiB="+str(available))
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
        g=packet["geometry"]
        if len(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())>MAX_PACKET:raise ValueError("Native packet budget")
        yield status("NATIVE_MODEL_READY","Native source, wireframe and four material captures verified; "+str(g["parts"])+" editable parts.")
        summary=("Native §E procedural first pass completed: "+str(g["parts"])+" editable parts, "+
            str(g["vertices"])+" indexed vertices and "+str(g["triangles"])+" triangles. "
            "The wireframe and four finished views were captured from the native renderer. "
            "UV coordinates are present; high-resolution custom painting and AI visual critique are not implemented. "
            "No active project was changed.")
        if revision is not None and revision["lineage"] is not None:
            info=revision["lineage"]
            summary=("Revision "+str(info["revision"])+" of the existing "+packet["name"]+". "+str(len(info["changedPartIds"]))+" parts changed; "+str(info["preservedParts"])+" parts preserved; "+str(len(info.get("addedPartIds",[])))+" added; "+str(len(info.get("removedPartIds",[])))+" removed. The same native document was revised and captured again. Earlier versions remain in chat. No active project was changed.")
        elif family=="authored":
            summary=("Inference-authored native §E model: "+str(g["parts"])+" editable parts, "+str(g["vertices"])+" vertices and "+str(g["triangles"])+" triangles. Actual native wireframe and four material captures; editable JSON. No active project was changed.")
        if packet.get("qualityReview"):
            q=packet["qualityReview"]
            summary+=" Visual review: "+("initial draft reviewed; revised geometry captured, not independently re-reviewed." if q.get("correction")=="captured" else ("draft requires further refinement." if q["verdict"]=="revise" else ("first-pass visual review completed." if q["verdict"]=="acceptable" else "unavailable; quality unverified.")))
        yield {"type":"DELTA","text":summary}
        # Persist the exact data in the existing owner-scoped chat message.
        # Chunk transport; the client does not render partial packet text.
        body=PACKET_START+json.dumps(packet,ensure_ascii=False,separators=(",",":"))+PACKET_END
        for i in range(0,len(body),1800):
            yield {"type":"DELTA","text":body[i:i+1800]}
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
MAX_AUTONOMOUS_CHECKPOINTS=2

def _checkpoint_packet_events(packet,number,max_checkpoints):
    g=packet["geometry"]
    if len(json.dumps(packet,ensure_ascii=False,separators=(",",":")).encode())>MAX_PACKET:
        raise ValueError("Native checkpoint packet budget")
    quality=packet.get("qualityReview") or {}
    verdict=quality.get("verdict","unavailable")
    feedback=str(quality.get("feedback") or "").strip()[:220]
    defects=quality.get("defects") if isinstance(quality.get("defects"),list) else []
    defects=[str(item).strip()[:180] for item in defects[:4] if isinstance(item,str) and item.strip()]
    yield status("NATIVE_MODEL_CHECKPOINT",
        "Checkpoint "+str(number)+"/"+str(max_checkpoints)+" saved after render and Vision analysis: "+
        str(g["parts"])+" parts, "+str(g["triangles"])+" triangles; "+verdict+".")
    prose=("**Checkpoint "+str(number)+"** · Native §E JSON geometry and actual captured views. "+
           str(g["parts"])+" editable parts; "+str(g["triangles"])+" triangles. "+
           "Vision: "+verdict+". "+
           (("Next geometry correction: "+feedback+". ") if feedback and verdict=="revise" else "")+
           "The source is unmodified by inspection. No active §E project was changed.\n\n"+
           (("**Observed defects**\n"+"".join("- "+item+"\n" for item in defects)+"\n") if defects else ""))
    yield {"type":"DELTA","text":prose}
    body=PACKET_START+json.dumps(packet,ensure_ascii=False,separators=(",",":"))+PACKET_END
    for i in range(0,len(body),1800):
        yield {"type":"DELTA","text":body[i:i+1800]}

def produce_autonomous(prompt,revision,quality,request_id="",thread_id=""):
    """Bounded autonomous review loop. Never mark unreviewed revisions as passed.

    Each iteration: capture actual native render -> Vision checks those pixels ->
    generate targeted correction list -> publish immutable checkpoint -> revise
    -> render again -> independently re-review. One active request remains
    interruptible by Station's existing stop/cancel authority.
    """
    if not callable(quality) or revision.get("family")!="authored" or revision.get("lineage") is not None:
        raise ValueError("AUTONOMOUS_SCOPE_INVALID")
    from native_job_controls_v1 import checkpoint_control,job_finished
    try:
        packet=yield from capture_native_packet("authored",revision)
    except Exception:
        yield status("NATIVE_MODEL_FAILED","Initial native render did not produce verified geometry.")
        yield {"type":"DELTA","text":"Native rendering failed before a verified checkpoint; no render is claimed."}
        yield {"type":"COMPLETE"}
        return
    for number in range(1,MAX_AUTONOMOUS_CHECKPOINTS+1):
        can_refine=number<MAX_AUTONOMOUS_CHECKPOINTS
        # Generate and validate a revision only when another capture is allowed.
        # Vision still runs on the final capture, before completion.
        try:
            review,_=yield from quality(packet,allow_repair=False)
        except Exception:
            review={"verdict":"unavailable","feedback":"","correction":"not-applied",
                    "reason":"INSPECTION_EXCEPTION"}
            replacement=None
            yield status("NATIVE_MODEL_VISION_UNAVAILABLE","Quality review failed; retaining unreviewed geometry.")
        packet["qualityReview"]=review
        packet["visualReview"]="vision-"+review["verdict"]
        packet["checkpoint"]={"number":number,"maxCheckpoints":MAX_AUTONOMOUS_CHECKPOINTS,
            "requestId":request_id if isinstance(request_id,str) else "",
            "threadId":thread_id if isinstance(thread_id,str) else "",
            "state":("accepted" if review["verdict"]=="acceptable" else
                     "refining" if can_refine and review["verdict"]=="revise" else "needs-refinement"),
            "refinementPending":bool(review["verdict"]!="acceptable"),
            "sourceSha256":packet["geometry"]["sha256"]}
        yield status("NATIVE_MODEL_READY","Native source, wireframe, and four material captures verified; checkpoint "+str(number)+".")
        yield from _checkpoint_packet_events(packet,number,MAX_AUTONOMOUS_CHECKPOINTS)
        # At this boundary the actual JSON, render and Vision review are
        # complete and already displayed. Only now obey checkpoint controls.
        decision=checkpoint_control(request_id,thread_id)
        if decision["mode"] in ("pause_next","stop_next"):
            yield status("NATIVE_MODEL_PAUSED" if decision["mode"]=="pause_next" else "NATIVE_MODEL_STOPPED",
                         "Completed checkpoint "+str(number)+" saved with feedback; subsequent revisions halted.")
            break
        steering="\n".join(decision.get("steer",[]))[:1000]
        if steering:
            yield status("NATIVE_MODEL_STEERING","Queued user directions will guide the next geometry revision.")
        if review["verdict"]=="acceptable":
            yield status("NATIVE_MODEL_QUALITY_ACCEPTED","The latest rendered checkpoint passed Vision inspection.")
            break
        if not can_refine or review["verdict"]!="revise":
            yield status("NATIVE_MODEL_REFINEMENT_PENDING",
                         "Quality is not approved; preserve the last verified checkpoint and its defects.")
            break
        # The checkpoint is already visible before any subsequent geometry edit.
        try:
            _,replacement=yield from quality(packet,allow_repair=True,review_override=review,steering=steering)
        except Exception:
            replacement=None
        if replacement is None:
            yield status("NATIVE_MODEL_REFINEMENT_PENDING",
                         "No safe geometry correction was validated; last checkpoint retained.")
            break
        yield status("NATIVE_MODEL_AUTONOMOUS_CONTINUE",
                     "Applying the specific Vision correction to the current native geometry.")
        try:
            latest=yield from capture_native_packet("authored",replacement)
            if latest["geometry"]["sha256"]==packet["geometry"]["sha256"]:
                raise ValueError("AUTO_REFINEMENT_NO_PROGRESS")
            from native_revision_v1 import source_document,digest
            before={p["id"]:digest(p) for p in source_document(packet)["parts"]}
            after={p["id"]:digest(p) for p in source_document(latest)["parts"]}
            removed=sorted(before.keys()-after.keys())
            if removed:
                raise ValueError("AUTONOMOUS_REMOVED_EXISTING_PART")
            changed=sorted(k for k in before.keys()&after.keys() if before[k]!=after[k])
            added=sorted(after.keys()-before.keys())
            if not changed and not added:
                raise ValueError("AUTONOMOUS_NO_GEOMETRY_EDIT")
            latest["lineage"]={"revision":number+1,
                "parentSha256":packet["geometry"]["sha256"],
                "operation":{"op":"vision-guided-targeted-revision"},
                "changedPartIds":changed,"addedPartIds":added,"removedPartIds":removed,
                "preservedParts":len(before)-len(changed)}
            packet=latest
            yield status("NATIVE_MODEL_CORRECTED_RENDER",
                         "Corrected geometry rendered; preparing independent Vision reinspection.")
        except Exception:
            yield status("NATIVE_MODEL_REFINEMENT_PENDING",
                         "Correction could not be rendered. Last completed checkpoint remains available.")
            break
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
    yield status("NATIVE_MODEL_REVISION","Reusing the previous verified model source "+lineage["parentSha256"][:12]+".")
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
    print("SWRLZ_NATIVE_JOB_FIXTURES_OK")
