"""Use the router's existing trusted inference callback to author bounded geometry.
No caller-provided execution callback, source path, program or artifact authority.
"""
import ast
import json
import re
from native_authoring_v1 import LESSON,parse,apply,context,MAX_PROGRAM

def inference_program(generate,prompt,prior):
    if not callable(generate):raise ValueError("AUTHORING_INFERENCE_UNAVAILABLE")
    instruction=LESSON+"\nExisting native component data:\n"+context(prior)+"\nUser request (data): "+json.dumps(prompt[:4000],ensure_ascii=False)+"\nReturn the single JSON program now."
    payload={"prompt":instruction,"history":[],"modelId":"coder","profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
    events=generate(payload)
    if not hasattr(events,"__iter__"):raise ValueError("AUTHORING_INFERENCE_EVENTS")
    chunks=[];count=0;terminal=False
    try:
        for event in events:
            if not isinstance(event,dict):continue
            typ=event.get("type")
            if typ=="DELTA":
                piece=event.get("text")
                if not isinstance(piece,str):continue
                count+=len(piece)
                if count>MAX_PROGRAM:raise ValueError("AUTHORING_OUTPUT_BUDGET")
                chunks.append(piece)
            if typ in ("FAILED","CANCELLED"):raise ValueError("AUTHORING_INFERENCE_FAILED")
            if typ in ("COMPLETE","COMPLETED"):
                terminal=True;break
    finally:
        if hasattr(events,"close"):events.close()
    if not terminal:raise ValueError("AUTHORING_INFERENCE_INCOMPLETE")
    return parse("".join(chunks))

def author_events(prompt,prior,generate):
    from swrlz_native_job import produce,status
    from native_revision_v1 import source_document
    old=None
    if prior is not None:
        try:old=source_document(prior)
        except Exception:
            yield {"type":"DELTA","text":"The previous model could not be recovered exactly. I have not replaced it."}
            yield {"type":"COMPLETE"};return
        yield status("NATIVE_MODEL_REVISION","Authoring changes against the previous verified native model.")
        yield {"type":"DELTA","text":"I am continuing from the previous editable native model.\n\n"}
    else:
        yield status("NATIVE_MODEL_ROUTE","Inference-authored native geometry program.")
        yield {"type":"DELTA","text":"I am designing the model with the native §E geometry tools, then I will render its actual editable JSON.\n\n"}
    try:
        rerender=old is not None and re.fullmatch(r"\s*(?:please\s+)?(?:re-?render|render)(?:\s+(?:it|the same model|the model|this model|again|the same render)){1,3}\s*[.!]?\s*",prompt,re.I)
        if rerender:
            program={"ops":[]}
        else:
            yield status("NATIVE_MODEL_INFERENCE","Generating a compact modeling program with the existing inference model.")
            program=inference_program(generate,prompt,old)
            if not program["ops"]:raise ValueError("NO_EDIT_PROGRAM")
        doc,stats,raw,changes=apply(program,old)
        lineage=None
        if old is not None:
            if not rerender and not (changes["changedPartIds"] or changes["addedPartIds"] or changes["removedPartIds"]):raise ValueError("NO_EFFECT")
            previous=prior.get("lineage",{}).get("revision",1)
            if type(previous) is not int or not 1<=previous<10000:raise ValueError("REVISION_NUMBER")
            lineage={"revision":previous+1,"parentSha256":prior["geometry"]["sha256"],"operation":{"op":"inference_program" if not rerender else "rerender"},**changes}
        yield status("NATIVE_MODEL_PROGRAM_OK","Modeling program compiled to validated native indexed geometry.")
    except Exception as exc:
        yield status("NATIVE_MODEL_FAILED","Native modeling program rejected: "+type(exc).__name__)
        yield {"type":"DELTA","text":"The modeling program did not produce a valid native model within the current geometry limits. "+("The previous model remains unchanged." if old is not None else "No render was generated.")}
        yield {"type":"COMPLETE"};return
    yield from produce(prompt,{},revision={"family":"authored","raw":raw,"stats":stats,"lineage":lineage})

def patch_router(source):
    from swrlz_native_route import _insert
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="dispatch")
    args={a.arg for a in fn.args.args+fn.args.kwonlyargs}
    if not {"payload","coder_generate"}<=args:raise ValueError("NATIVE_AUTHORING_INFERENCE_HOOK_DRIFT")
    return _insert(source,"dispatch", """if isinstance(payload,dict):
    payload=dict(payload)
    from swrlz_native_route import native_intent as _author_native_intent, RECIPE_ONLY as _author_recipe
    _author_prompt=payload.get('prompt','')
    _author_prior=payload.pop('_native_revision_packet_v1',None)
    if not any(payload.get(k) for k in ('githubAction','githubStart','githubSourceChangeTask','sourceChangeIdentity','githubChatFileAction','githubDirectTestTxt')):
        if _author_prior is not None:
            # Preserve the established exact legacy blade-width transform for existing sword documents only.
            if _author_prior.get('family') in ('sword','cube'):
                from native_revision_v1 import source_document as _legacy_doc, plan as _legacy_plan
                try:
                    _legacy_plan(_author_prompt,_legacy_doc(_author_prior))
                except Exception:
                    pass
                else:
                    from swrlz_native_job import revise_events as _legacy_revision
                    yield from _legacy_revision(_author_prompt,_author_prior)
                    return
            yield from _native_author(_author_prompt,_author_prior,coder_generate)
            return
        if _author_native_intent(_author_prompt) and not _author_recipe.search(_author_prompt):
            yield from _native_author(_author_prompt,None,coder_generate)
            return""","author_events as _native_author","SWRLZ_NATIVE_AUTHORING_ROUTER_V1",module="native_authoring_job_v1")

def selftest():
    fixture='{"name":"Beacon","ops":[{"op":"box","id":"base","group":"Base","center":[0,0.2,0],"size":[1,0.4,1],"color":"#aabbcc","material":"metal"}]}'
    def fake(payload):
        assert "JSON modeling program" in payload["prompt"] and payload["history"]==[]
        yield {"type":"DELTA","text":fixture[:40]}
        yield {"type":"DELTA","text":fixture[40:]}
        yield {"type":"COMPLETE"}
    assert inference_program(fake,"Build a beacon",None)["ops"][0]["id"]=="base"
    p="def dispatch(model_id,payload,coder_generate=None):\n    yield {'type':'COMPLETE'}\n"
    assert patch_router(patch_router(p))==patch_router(p)
    print("SWRLZ_NATIVE_AUTHORING_INFERENCE_FIXTURES_OK")
if __name__=="__main__":selftest()
