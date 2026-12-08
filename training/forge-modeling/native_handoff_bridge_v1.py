"""Native production -> existing Forge host batch adapter.

Only called with the server-sealed AuthorizedForgeContext, never a model
plan or caller-supplied editor capability. The current production worker
creates new assets; occupied scenes are deliberately not mutated here.
"""
import base64
import gzip
import hashlib
import io
import json
import re

from swrlz_native_job import packet_from_output

MAX_MODEL = 200000
MAX_OPERATION = 64000
HEX = re.compile(r"[a-f0-9]{64}")

def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def empty_target(snapshot):
    if not isinstance(snapshot, dict):
        return False
    native = snapshot.get("nativeModelHandoff")
    return (isinstance(native, dict)
            and native.get("schema") == "swrlz-native-handoff-v1"
            and type(native.get("documentIdentity")) is int and native["documentIdentity"] > 0
            and native.get("empty") is True and native.get("clean") is True
            and native.get("busy") is False and native.get("preview") is False
            and snapshot.get("workspace") == "model-atelier"
            and snapshot.get("mode") == "edit"
            and snapshot.get("dirty") is False
            and type(snapshot.get("totalMeshes")) is int and snapshot["totalMeshes"] == 0
            and type(snapshot.get("totalActors")) is int and snapshot["totalActors"] == 0)

def validate_operation(snapshot, op):
    if not empty_target(snapshot):
        raise ValueError("NATIVE_MODEL_TARGET_NOT_EMPTY_CLEAN")
    if not isinstance(op, dict) or set(op) != {"op","modelGzip","artifactSha256","partIds","documentIdentity"}:
        raise ValueError("NATIVE_MODEL_OPERATION_SHAPE")
    if op["op"] != "native_model.place_empty" or type(op["documentIdentity"]) is not int or op["documentIdentity"] != snapshot["nativeModelHandoff"]["documentIdentity"]:
        raise ValueError("NATIVE_MODEL_TARGET_CHANGED")
    if not isinstance(op["artifactSha256"],str) or not HEX.fullmatch(op["artifactSha256"]):
        raise ValueError("NATIVE_MODEL_DIGEST")
    if not isinstance(op["modelGzip"],str) or len(_json(op)) > MAX_OPERATION:
        raise ValueError("NATIVE_MODEL_BATCH_BUDGET")
    compressed = base64.b64decode(op["modelGzip"], validate=True)
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        raw = stream.read(MAX_MODEL+1)
    if len(raw) > MAX_MODEL or hashlib.sha256(raw).hexdigest() != op["artifactSha256"]:
        raise ValueError("NATIVE_MODEL_SOURCE_MISMATCH")
    doc = json.loads(raw)
    if not isinstance(doc,dict) or doc.get("schema") != "swyrl-model-atelier-v1" or "model" in doc:
        raise ValueError("NATIVE_MODEL_DOCUMENT")
    parts = doc.get("parts")
    if not isinstance(parts,list) or not 1 <= len(parts) <= 64:
        raise ValueError("NATIVE_MODEL_PARTS")
    ids = [p.get("id") if isinstance(p,dict) else None for p in parts]
    if any(not isinstance(p,str) or not 1 <= len(p) <= 160 for p in ids) or len(set(ids)) != len(ids) or sorted(ids) != op["partIds"]:
        raise ValueError("NATIVE_MODEL_PART_IDS")
    return op

def operation_from_packet(packet, snapshot):
    # Same packet verification used by the working render job. No second geometry build.
    packet = packet_from_output(_json(packet))
    if not empty_target(snapshot):
        return None
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(packet["modelGzip"],validate=True))) as stream:
        doc=json.loads(stream.read(MAX_MODEL+1))
    op={"op":"native_model.place_empty","modelGzip":packet["modelGzip"],
        "artifactSha256":packet["geometry"]["sha256"],
        "partIds":sorted(p["id"] for p in doc["parts"]),
        "documentIdentity":snapshot["nativeModelHandoff"]["documentIdentity"]}
    return validate_operation(snapshot,op)

def register_verified_packet(runtime, context, packet):
    """Use the existing batch/lease transport; do not start a second renderer."""
    if context is None:
        return {"status":"chat_only"}
    runtime.revalidate(context, require_snapshot=True)
    snapshot=context.model_context()
    op=operation_from_packet(packet,snapshot)
    if op is None:
        return {"status":"confirmation_required" if snapshot.get("workspace")=="model-atelier" and snapshot.get("mode")=="edit" and (snapshot.get("totalMeshes") or snapshot.get("totalActors") or snapshot.get("dirty")) else "blocked",
                "reason":"Editor is occupied, dirty, or not ready; rendered artifact remains in chat."}
    batch_id=runtime.create_native_model_batch(context,op)
    return {"status":"registered","batchId":batch_id,"operation":op,**context.public_binding()}

def receipt_matches(receipt, op):
    if not isinstance(receipt,dict) or receipt.get("status")!="finished" or receipt.get("allSucceeded") is not True:
        return False
    rows=receipt.get("receipts")
    return (isinstance(rows,list) and len(rows)==1 and isinstance(rows[0],dict)
            and rows[0].get("ok") is True and rows[0].get("op")==op["op"]
            and rows[0].get("artifactSha256")==op["artifactSha256"]
            and rows[0].get("partIds")==op["partIds"])


def handoff_events(runtime, context, packet):
    """Private generation hook. Only public batch correlation leaves the server."""
    if context is None:
        return
    try:
        result = register_verified_packet(runtime, context, packet)
        if result["status"] != "registered":
            if result["status"] == "confirmation_required":
                yield {"type":"DELTA","text":"\n\nYour active §E workspace contains existing or unsaved work. I preserved it. The generated model remains attached in chat; placement needs your explicit choice."}
            else:
                yield {"type":"DELTA","text":"\n\nThe editor is not ready for automatic placement. The generated model remains attached in chat."}
            return
        batch = result["batchId"]
        if not isinstance(batch, str) or not re.fullmatch(r"[a-f0-9]{32}", batch):
            raise ValueError("NATIVE_INVALID_BATCH")
        yield {"type":"FORGE_BATCH_READY","batchId":batch,**context.public_binding()}
        receipt = runtime.wait_batch(context,batch,timeout=30)
        if isinstance(receipt,dict) and receipt.get("batchId")==batch and receipt_matches(receipt,result["operation"]):
            yield {"type":"DELTA","text":"\n\n§E confirmed placement of the exact generated model in your empty workspace. Save explicitly to retain the project."}
        else:
            yield {"type":"DELTA","text":"\n\n§E placement was not confirmed. The verified model is still attached in chat; inspect the editor before retrying."}
    except Exception:
        yield {"type":"DELTA","text":"\n\nThe editor connection could not confirm placement. The verified model remains attached in chat."}

def patch_embed_runtime(source):
    """Candidate source overlay. Does not change account_only or expose a new route."""
    anchor="def create_batch(context, operations):"
    replacement="""def create_batch(context, operations):
    return _create_batch(context, operations, native_model=False)


def create_native_model_batch(context, operation):
    return _create_batch(context, [operation], native_model=True)


def _create_batch(context, operations, *, native_model):"""
    gate="    from forge_chat_actions import validate_operations\n    operations = validate_operations(context, operations)"
    replacement_gate="""    if native_model:
        from native_handoff_bridge_v1 import validate_operation
        if len(operations) != 1:
            _error(400, "FORGE_NATIVE_MODEL_SINGLE_OPERATION_REQUIRED")
        operations = [validate_operation(lease["context"], operations[0])]
    else:
        from forge_chat_actions import validate_operations
        operations = validate_operations(context, operations)"""
    if source.count(anchor)!=1 or source.count(gate)!=1:
        raise ValueError("FORGE_NATIVE_HANDOFF_RUNTIME_DRIFT")
    result=source.replace(anchor,replacement,1).replace(gate,replacement_gate,1)
    compile(result,"forge_embed_runtime.py","exec")
    return result

def selftest():
    from swrlz_native_geometry import build
    from copy import deepcopy
    import ast
    import copy
    import math
    from pathlib import Path
    # Execute the actual transport sanitizer, without importing its web/storage dependencies.
    source = Path(__file__).resolve().parents[2]/"infra/account-storage/postgres/forge_embed_runtime.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    names = {"MAX_CONTEXT_BYTES", "_SENSITIVE_KEYS"}
    nodes = [n for n in tree.body if (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets)) or (isinstance(n, ast.FunctionDef) and n.name == "_safe_json")]
    def transport_error(status, reason):
        raise ValueError(reason)
    scope = {"_error": transport_error, "math": math, "copy": copy, "json": json, "hashlib": hashlib}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), scope)
    safe_json = scope["_safe_json"]
    try: safe_json({"nested": {"token": 1}})
    except ValueError as exc: assert str(exc) == "FORGE_CONTEXT_CREDENTIAL_OR_PROTOTYPE_FIELD"
    else: raise AssertionError("credential filter was weakened")
    snap={"workspace":"model-atelier","mode":"edit","dirty":False,"totalMeshes":0,"totalActors":0,
          "nativeModelHandoff":{"schema":"swrlz-native-handoff-v1","documentIdentity":1,"empty":True,"clean":True,"busy":False,"preview":False}}
    for family in ("cube","sword"):
        doc,stats,raw=build(family)
        jpg=bytes((255,216))+b"fixture"
        packet={"schema":"swrlz-native-production-packet-v1","renderer":"§E","activeProjectApply":"not_run",
                "rendererSourceSha256":"a"*64,"viewReceipts":[{}]*4,
                "geometry":stats,"modelGzip":base64.b64encode(gzip.compress(raw,mtime=0)).decode(),
                "previewJpeg":base64.b64encode(jpg).decode(),"previewSha256":hashlib.sha256(jpg).hexdigest()}
        op=operation_from_packet(packet,snap)
        assert op["artifactSha256"]==hashlib.sha256(raw).hexdigest()
        assert validate_operation(snap,op)==op
        assert safe_json(snap)[0] == snap
        assert safe_json([op], 65536)[0] == [op]
        for change in ({"totalMeshes":1},{"totalActors":1},{"dirty":True},{"mode":"play"}):
            assert operation_from_packet(packet,{**snap,**change}) is None
        changed=deepcopy(snap);changed["nativeModelHandoff"]["documentIdentity"]=2
        try:validate_operation(changed,op)
        except ValueError:pass
        else:raise AssertionError("stale target accepted")
        bad={**op,"artifactSha256":"b"*64}
        try:validate_operation(snap,bad)
        except ValueError:pass
        else:raise AssertionError("tampered model accepted")
        result={"status":"finished","allSucceeded":True,"receipts":[{"ok":True,"op":op["op"],"artifactSha256":op["artifactSha256"],"partIds":op["partIds"]}]}
        assert receipt_matches(result,op)
        assert not receipt_matches({**result,"status":"timeout"},op)
        assert register_verified_packet(None,None,packet)=={"status":"chat_only"}

        from types import SimpleNamespace
        binding={"leaseId":"lease","threadId":"thread","generationId":"generation","projectId":"project"}
        ctx=SimpleNamespace(model_context=lambda:snap,public_binding=lambda:binding)
        batch="1"*32
        registrations=[]
        def register(context, operation):
            assert context is ctx
            assert operation==op
            registrations.append(operation)
            return batch
        runtime=SimpleNamespace(revalidate=lambda context,require_snapshot: None,
            create_native_model_batch=register,
            wait_batch=lambda context,batchId,timeout: {"batchId":batch,**result})
        stream=handoff_events(runtime,ctx,packet)
        ready=next(stream)
        assert ready=={"type":"FORGE_BATCH_READY","batchId":batch,**binding}
        assert "confirmed placement" in next(stream)["text"]
        assert len(registrations)==1
        assert list(handoff_events(runtime,None,packet))==[]
        occupied=SimpleNamespace(model_context=lambda:{**snap,"totalMeshes":1},public_binding=lambda:binding)
        assert "preserved" in list(handoff_events(runtime,occupied,packet))[0]["text"]
        assert len(registrations)==1
        runtime.wait_batch=lambda *args,**kwargs: {"batchId":"2"*32,**result}
        assert "not confirmed" in list(handoff_events(runtime,ctx,packet))[-1]["text"]
        print("SWRLZ_NATIVE_HANDOFF_PACKET_OK",family,len(_json(op)))
    print("SWRLZ_NATIVE_HANDOFF_BRIDGE_FIXTURES_OK")

if __name__=="__main__":
    selftest()
