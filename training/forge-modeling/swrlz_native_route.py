"""Native asset intent is not repository continuation or ordinary programming.

Source-preserving patches for the existing Station/OVH deployment. This route
does not claim an artifact exists when the native production worker is absent.
Explicit code/repository requests keep their existing authority and validators.
"""
import ast
import re
from swrlz_classifier_receipts import observe_match, receipt

MARK="SWRLZ_NATIVE_ROUTE_V3"
NATIVE=re.compile(r"§e|\bswyrl-model-atelier-v1\b|\b(?:3d|native\s+(?:model|geometry|json)|model\s+(?:forge|studio|viewer))\b",re.I)
# Match an affirmative deliverable at the beginning, not a mention inside
# unrelated source, a quote, a song, a programming question, or history.
ASSET_REQUEST=re.compile(
    r"^\s*(?:(?:please|can you|could you|would you)\s+)*"
    r"(?:create|generate|build|construct|design|make|render|sculpt|texture|refine|model|preview|improve)\b"
    r"(?:(?![.!?\n]).){0,140}?\b(?:weapon|sword|axe|staff|shield|armor|armour|mesh|geometry|character|creature|dragon|building|prop|environment|terrain|asset|cube|sphere|model|sculpture)\b",re.I)
EXPLICIT_NATIVE_ASSET=re.compile(r"^\s*(?:(?:please|can you|could you|would you)\s+)*(?:create|generate|build|construct|design|make|render|sculpt)\b[^\n.!?]{0,140}?(?:\b3d\b|native\s+§e|§e\s+native)",re.I)
# Short affirmative modeling commands for concrete physical assets; ordinary
# "make/write" requests without an explicit native format remain ordinary chat.
SHORT_MODEL_REQUEST=re.compile(r"^\s*(?:(?:please|can you|could you)\s+)*(?:render|model|sculpt)\s+(?:an?\s+|the\s+)?(?:[a-z-]+\s+){0,4}(?:lantern|lamp|chair|table|vase|cup|bottle|crate|barrel|chest|door|arch|tower|tree|rock|sword|axe|shield|staff|helmet|armor|armour|dragon|creature|cube|sphere|statue|vehicle|boat|house|robot|character|weapon|prop)\b",re.I)
CODE_DELIVERABLE=re.compile(
    r"\b(?:write|implement|create|generate|build|fix|edit|modify|patch|update)\s+"
    r"(?:(?:a|an|the|our|my|new|existing|native|§e|python|javascript|typescript|c\+\+|rust|java|shell|server|client)\s+){0,6}"
    r"(?:script|program|function|source\s+code|code|plugin|application|app|engine|module|importer|renderer|api|library|class|repository|workflow|test)\b"
    r"|\b(?:github|repository|pull\s+request|commit|deploy|patch)\b",re.I)
MUSIC_TARGET=re.compile(
    r"^\s*(?:(?:please|can you|could you|would you)\s+)*"
    r"(?:write|create|generate|make|compose|produce|remix|revise|rewrite|render|build|design)\b"
    r"(?:(?![.!?\n]).){0,85}?\b(?:song|lyrics?|rap|melody|music|soundtrack|verse|chorus|beat|audio|instrumental|jingle)\b",re.I)
NONMUSIC_TARGET=re.compile(
    r"^\s*(?:(?:please|can you|could you|would you)\s+)*"
    r"(?:write|create|generate|make|compose|produce|design|build|render|construct|sculpt)\b"
    r"(?:(?![.!?\n]).){0,70}?\b(?:weapon|sword|axe|staff|shield|armor|armour|mesh|geometry|character|creature|dragon|building|prop|environment|terrain|asset|cube|sphere|model|sculpture|story|novel|painting|logo|diagram|website|game|recipe|function|script|program|document|email|report|article|poem|poster)\b",re.I)
RECIPE_ONLY=re.compile(r"\b(?:one[- ]sentence\s+)?(?:construction\s+)?recipe\s+only\b|\b(?:only|just)\s+(?:a\s+)?(?:construction\s+)?recipe\b",re.I)

def native_intent(prompt):
    if not isinstance(prompt,str):
        return None
    prompt=prompt[:16000]
    short=SHORT_MODEL_REQUEST.search(prompt)
    asset=observe_match(ASSET_REQUEST.search(prompt) or EXPLICIT_NATIVE_ASSET.search(prompt) or short,"native-route.asset")
    native=observe_match(NATIVE.search(prompt) or short,"native-route.format")
    music=observe_match(MUSIC_TARGET.search(prompt),"native-route.music-target")
    if not asset or not native or CODE_DELIVERABLE.search(prompt):
        return None
    if music and music.end()<=asset.end():
        return None
    # Preserve mixed explicit audio requests rather than silently dropping them.
    if re.search(r"\b(?:and|also|then)\s+(?:write|create|compose|generate|produce|make)\s+(?:an?\s+)?(?:original\s+)?(?:song|music|soundtrack|lyrics?|audio|beat)\b",prompt,re.I):
        return None
    return {"asset":asset.group(0),"assetSpan":asset.span(),"native":native.group(0),"nativeSpan":native.span()}

def excludes_music(prompt):
    if not isinstance(prompt,str):
        return False
    text=prompt[:16000]
    target=observe_match(NONMUSIC_TARGET.search(text) or EXPLICIT_NATIVE_ASSET.search(text) or SHORT_MODEL_REQUEST.search(text),"music-gate.nonmusic-target")
    music=observe_match(MUSIC_TARGET.search(text),"music-gate.music-target")
    if not target:
        return False
    if music and music.end()<=target.end():
        return False
    if re.search(r"\b(?:and|also|then)\s+(?:write|create|compose|generate|produce|make)\s+(?:an?\s+)?(?:original\s+)?(?:song|music|soundtrack|lyrics?|audio|beat)\b",text,re.I):
        return False
    return True

def native_events(prompt, match):
    # Send actual visible text immediately, not a silent queued status.
    # No unconnected renderer, tool invocation, or production job is implied.
    yield {"type":"STATUS","phase":"NATIVE_MODEL_ROUTE","reason":"Native asset request: explicit model creation + native §E format; not ordinary code or music."}
    yield {"type":"STATUS","phase":"CLASSIFIER_EVIDENCE","reason":"Native route: asset span "+str(list(match["assetSpan"]))+"; native-format span "+str(list(match["nativeSpan"]))}
    for field, span in (("asset","assetSpan"),("native","nativeSpan")):
        evidence=receipt("native-route."+field,"native-model","user_prompt",evidence_kind="regex-match",matched=True,span=match[span],match_text=match[field])
        if "matchedText" in evidence:
            yield {"type":"STATUS","phase":"CLASSIFIER_EVIDENCE","reason":"Native "+field+" trigger: "+repr(evidence["matchedText"])}
    if RECIPE_ONLY.search(prompt):
        if re.search(r"\bcube\b",prompt,re.I):
            answer="Construct an indexed cube mesh with six UV-mapped faces, an editable root part and native Y-up transforms."
        else:
            answer="Construct editable native §E mesh parts with indexed geometry, UVs, materials, stable component IDs and native Y-up transforms."
        yield {"type":"DELTA","text":answer}
        yield {"type":"COMPLETE"}
        return
    yield {"type":"DELTA","text":"I understand that you want an editable native §E model and previews of its actual geometry.\n\n"}
    from swrlz_native_job import produce
    yield from produce(prompt,match)


def _insert(source, function, block, import_name, marker, module="swrlz_native_route"):
    if marker in source:
        return source
    tree=ast.parse(source)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==function]
    if len(nodes)!=1:
        raise ValueError("NATIVE_FUNCTION_DRIFT:"+function)
    fn=nodes[0]
    first=fn.body[0]
    doc=isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str)
    position=first.end_lineno if doc else first.lineno-1
    lines=source.splitlines(keepends=True)
    indent=" "*(first.col_offset if not doc else fn.col_offset+4)
    if not indent or len(indent)>16:
        raise ValueError("NATIVE_FUNCTION_INDENT_DRIFT:"+function)
    lines[position:position]=[indent+"# "+marker+"\n",indent+"from "+module+" import "+import_name+"\n"]+[indent+l+"\n" for l in block.splitlines()]
    result="".join(lines)
    compile(result,"<native route patch>","exec")
    return result

def patch_music(source):
    marker=MARK+"_MUSIC"
    if marker in source:return source
    tree=ast.parse(source)
    # Some historical versions define a wrapper with the same name.
    # Patch the final effective definition only, preserving prior helpers.
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="creative_music_transform_request"]
    if not nodes:
        raise ValueError("MUSIC_CLASSIFIER_MISSING")
    fn=nodes[-1]
    if not fn.args.args or fn.args.args[0].arg!="prompt":
        raise ValueError("MUSIC_PROMPT_ARGUMENT_DRIFT")
    first=fn.body[0]
    doc=isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str)
    i=first.end_lineno if doc else first.lineno-1
    indent=" "*(fn.col_offset+4)
    lines=source.splitlines(keepends=True)
    lines[i:i]=[indent+"# "+marker+"\n",
        indent+"from swrlz_native_route import excludes_music as _swrlz_excludes_music\n",
        indent+"if _swrlz_excludes_music(prompt):\n",
        indent+"    return False\n"]
    result="".join(lines)
    compile(result,"<music route patch>","exec")
    return result

def patch_github(source):
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="is_github_conversation")
    if not fn.args.args or fn.args.args[0].arg!="prompt":
        raise ValueError("GITHUB_CONTINUATION_PROMPT_DRIFT")
    return _insert(source,"is_github_conversation",
        "if _swrlz_native_intent(prompt):\n    return False",
        "native_intent as _swrlz_native_intent",MARK+"_GITHUB")

def patch_router(source):
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="dispatch")
    if "payload" not in [a.arg for a in fn.args.args+fn.args.kwonlyargs]:
        raise ValueError("NATIVE_ROUTER_PAYLOAD_DRIFT")
    if not any(isinstance(n,(ast.Yield,ast.YieldFrom)) for n in ast.walk(fn)):
        raise ValueError("NATIVE_ROUTER_GENERATOR_DRIFT")
    block="""_native_prompt=payload.get('prompt','') if isinstance(payload,dict) else ''
_native_match=_swrlz_native_intent(_native_prompt)
if _native_match and not any(payload.get(k) for k in ('githubAction','githubStart','githubSourceChangeTask','sourceChangeIdentity','githubChatFileAction','githubDirectTestTxt')):
    yield from _swrlz_native_events(_native_prompt,_native_match)
    return"""
    return _insert(source,"dispatch",block,
        "native_intent as _swrlz_native_intent, native_events as _swrlz_native_events",MARK+"_ROUTER")

def patch_router_history(source):
    return _insert(source,"dispatch",
        "if isinstance(payload,dict):\n    payload=dict(payload)\n    _swrlz_clean_history(payload)",
        "clean_history as _swrlz_clean_history","SWRLZ_NATIVE_WORKER_HISTORY_V1",module="swrlz_native_job")

def patch_ui(source):
    marker=MARK+"_UI"
    if marker in source:return source
    anchor="      const activityLabelsV238={"
    if source.count(anchor)!=1:raise ValueError("NATIVE_ACTIVITY_UI_DRIFT")
    return source.replace(anchor,anchor+'\n        // '+marker+'\n        NATIVE_MODEL_ROUTE:"Native model production",NATIVE_MODEL_WORKER_UNAVAILABLE:"Native worker unavailable",',1)

def selftest():
    import sys
    sys.modules["swrlz_native_route"]=sys.modules[__name__]
    sword="Create an original legendary weapon called Eclipse Sovereign. Use our native §E model-production format. Preserve the final model as editable native JSON. Render the actual generated model."
    cube="Create a native §E cube model. Give a one-sentence construction recipe only."
    for prompt in (sword,cube,"Build a 3D armor mesh","Render the model in §E","Create a 3D lantern","Make a native §E griffin","Render a lantern","Model a wooden chair","Sculpt a dragon"):
        assert native_intent(prompt),prompt
        assert excludes_music(prompt),prompt
    for prompt in ("Write a Python function double(x)","Create a Python script to generate a 3D model","Create an original song about §E 3D models","Fix the GitHub importer for native §E models","Explain a 3D model","Create a §E 3D model and compose a song","Render a song about a lantern","Make a chair","Model a financial plan"):
        assert not native_intent(prompt),prompt
    for prompt in ("Create an original song about a sword","Write original lyrics about a model","Remix it","Create an original story and compose a song"):
        assert not excludes_music(prompt),prompt
    assert excludes_music("Create an original legendary weapon")
    assert excludes_music("Create an original story about a song")
    music="def creative_music_transform_request(prompt):\n    return True\n"
    ns={};exec(patch_music(music),ns)
    assert ns["creative_music_transform_request"](sword) is False
    assert ns["creative_music_transform_request"]("Create an original song") is True
    github="def is_github_conversation(prompt):\n    return True\n"
    ns={};exec(patch_github(github),ns)
    assert ns["is_github_conversation"](cube) is False
    assert ns["is_github_conversation"]("Continue GitHub work") is True
    router="def dispatch(model_id,payload):\n    yield {'type':'DELTA','text':'existing'}\n"
    candidate=patch_router(router)
    assert patch_router(candidate)==candidate
    from types import SimpleNamespace
    prior_job=sys.modules.get("swrlz_native_job")
    def fake_produce(prompt,match):
        yield {"type":"STATUS","phase":"NATIVE_MODEL_TEST_WORKER","reason":"offline fixture only"}
        yield {"type":"COMPLETE"}
    sys.modules["swrlz_native_job"]=SimpleNamespace(produce=fake_produce)
    ns={};exec(candidate,ns)
    events=list(ns["dispatch"]("700m",{"prompt":sword}))
    if prior_job is not None:sys.modules["swrlz_native_job"]=prior_job
    else:sys.modules.pop("swrlz_native_job",None)
    assert events[0]["phase"]=="NATIVE_MODEL_ROUTE"
    assert any(e.get("phase")=="NATIVE_MODEL_TEST_WORKER" for e in events)
    assert events[-1]["type"]=="COMPLETE"
    assert not any("existing" in e.get("text","") for e in events)
    assert list(ns["dispatch"]("700m",{"prompt":sword,"githubAction":True}))==[{"type":"DELTA","text":"existing"}]
    assert list(ns["dispatch"]("700m",{"prompt":"Write a Python function"}))==[{"type":"DELTA","text":"existing"}]
    assert "cube mesh" in list(ns["dispatch"]("700m",{"prompt":cube}))[-2]["text"]
    assert "NATIVE_MODEL_ROUTE" in patch_ui("      const activityLabelsV238={}")
    # Exercise the exact composed live router patch on a normal request,
    # with the real history module (not the simulated production worker).
    from swrlz_native_job import PACKET_START, PACKET_END
    combined=patch_router_history(candidate)
    assert patch_router_history(combined)==combined
    assert "from swrlz_native_job import clean_history" in combined
    history_router="def dispatch(model_id,payload):\n    yield {'type':'DELTA','text':payload['history'][0]['text']}\n"
    composed=patch_router_history(patch_router(history_router))
    ns={};exec(compile(composed,"<composed runtime fixture>","exec"),ns)
    payload={"prompt":"Write a Python function","history":[{"role":"assistant","text":"Earlier"+PACKET_START+"{}"+PACKET_END}]}
    actual=list(ns["dispatch"]("700m",payload))
    assert len(actual)==1 and "attached" in actual[0]["text"]
    assert "{}" in payload["history"][0]["text"]
    assert list((exec(compile(combined,"<live router fixture>","exec"),ns) or ns["dispatch"]("700m",{"prompt":"2+2"})))==[{"type":"DELTA","text":"existing"}]
    print("SWRLZ_NATIVE_ROUTER_COMPOSITION_OK")
    print("SWRLZ_NATIVE_ROUTE_V3_FIXTURES_OK")

if __name__=="__main__":
    selftest()
