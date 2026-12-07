"""Shared §C route evidence contract and observational source integration.

A receipt describes an actual decision, not a second classifier's guess.
No classification, authorization, routing priority, or candidate acceptance
is changed. Raw arbitrary text is not written into shared status/log channels.
"""
import ast
import contextvars
import re

MARK = "SWRLZ_CLASSIFIER_EVIDENCE_V1"
SCHEMA = "swrlz-route-evidence-v1"
_TRACE = contextvars.ContextVar("swrlz_route_evidence", default=None)
# Only common routing vocabulary may be displayed verbatim in status reasons.
# Other matches retain their real source offsets; a future owner-scoped
# source viewer can resolve those without copying private text to diagnostics.
VOCAB = set("""create creating creation generate generating generation build building
design designing render rendering rendered preview model models modeling modelling
native geometry 3d 2d asset assets forge studio viewer json mesh meshes sword weapon
armor armour character texture textures topology uv uvs code coding programming
script scripts python javascript html css app application project repository github
file files edit editing update fix repair function implement implementation
music musical song songs lyrics lyric rap rhyme rhymes melody beat verse chorus
soundtrack original creative write writing make making compose composition
cannot can not unable search web internet directly no access lookup browse
new existing continue continuation prompt response user assistant tool
please a an the of to for in on with as and or from into it this that
swyrlz e c §e §c actual custom legendary requirements requirement construct preserve
provide production workflow execute inspect identify correct rerender refinement
editable valid format capabilities component components layered detail detailed
artifact artifacts request requested final output outputs complete return only
original generating generated directly external rendering engines
""".split())
CLASSIFIERS = {
    "programming_intent": "programming",
    "music_model_policy": "music-policy",
    "creative_music_request": "creative-music",
    "creative_music_transform_request": "music-transform",
    "is_github_conversation": "github-continuation",
    "is_github_command": "github-command",
    "explicit_repo_request": "github-explicit",
    "classify_online_request": "online-tools",
}
ORIGINS = {"user_prompt", "assistant_response", "generated_code", "tool_result",
           "history", "derived_input", "explicit_selection", "structured_context"}
MAX_MATCHES = 12
MAX_EVENTS = 24

def ident(value):
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,60}", value):
        return value
    return "not exposed"

def receipt(rule, destination, origin, *, evidence_kind, matched=None, span=None,
            source_ref=None, match_text=None):
    """Common producer API. Supply values from the original decision site."""
    row = {"schema": SCHEMA, "rule": ident(rule), "destination": ident(destination),
           "origin": origin if origin in ORIGINS else "derived_input",
           "evidenceKind": ident(evidence_kind)}
    if type(matched) is bool:
        row["matched"] = matched
    if isinstance(span, (tuple, list)) and len(span) == 2 and all(type(x) is int and x >= 0 for x in span):
        row["span"] = list(span)
    if isinstance(source_ref, str):
        row["sourceRef"] = ident(source_ref)
    if isinstance(match_text, str) and len(match_text) <= 64:
        # Allow words plus limited punctuation, not arbitrary names, secrets,
        # URLs, numbers, or even an entire private source string.
        words = re.findall(r"[\w§]+", match_text.casefold())
        if words and all(w in VOCAB for w in words) and re.fullmatch(r"[\w§ \t'’.,!?-]+", match_text):
            row["matchedText"] = match_text
    return row

def observe_match(match, site):
    """Observe and return the original regex object, including capture groups."""
    scope = _TRACE.get()
    if scope is None or not isinstance(match, re.Match) or len(scope["matches"]) >= MAX_MATCHES:
        return match
    try:
        origin = scope["origin"] if isinstance(match.string, str) and match.string == scope["text"] else "derived_input"
        scope["matches"].append(receipt(site, scope["kind"], origin,
            evidence_kind="regex-match", matched=True, span=match.span(), match_text=match.group(0)))
    except Exception:
        pass
    return match

def observe_contains(needle, haystack, negated, site):
    """Perform the original membership operation once, then locate its evidence."""
    present = needle in haystack
    scope = _TRACE.get()
    if present and scope is not None and type(needle) is str and type(haystack) is str and needle and len(scope["matches"])<MAX_MATCHES:
        try:
            a=haystack.find(needle)
            origin=scope["origin"] if haystack==scope["text"] else "derived_input"
            scope["matches"].append(receipt(site,scope["kind"],origin,
                evidence_kind="literal-membership",matched=not negated,span=(a,a+len(needle)),match_text=needle))
        except Exception:
            pass
    return not present if negated else present

def observed_call(fn, pending, kind, origin, *args, **kwargs):
    """Execute the existing classifier once and preserve its exact return value."""
    text = args[0] if args and isinstance(args[0], str) else kwargs.get("prompt", kwargs.get("text"))
    scope = {"kind": kind, "origin": origin, "text": text, "matches": []}
    token = _TRACE.set(scope)
    try:
        value = fn(*args, **kwargs)
    finally:
        _TRACE.reset(token)
    try:
        if kind == "programming":
            decision = value.get("codingTask") if isinstance(value, dict) and type(value.get("codingTask")) is bool else None
            source = ident(value.get("source")) if isinstance(value, dict) else "not exposed"
            pending.append("Programming: codingTask="+str(decision)+"; rule="+source+"; origin="+origin)
        elif kind == "music-policy":
            pending.append("Music policy: "+("present" if value else "empty")+"; origin="+origin)
        elif isinstance(value, dict):
            keys = ("creative", "requested", "active", "isMusic", "enabled", "codingTask")
            details = "; ".join(k+"="+str(value[k]) for k in keys if type(value.get(k)) is bool)
            pending.append(kind+": "+(details or "structured result")+"; destination="+ident(value.get("kind"))+"; origin="+origin)
        else:
            pending.append(kind+": "+("matched" if value is True else "not matched" if value is False or value is None else "non-boolean result")+"; origin="+origin)
        if not scope["matches"]:
            pending.append(kind+": no literal match observed; decision may be contextual.")
        for item in scope["matches"]:
            a,b = item["span"]
            phrase = item.get("matchedText")
            # These are contributing matcher observations; not automatically
            # claimed to be the winning predicate of a composite classifier.
            pending.append(("Match " if item.get("matched",True) else "Excluded match ")+item["rule"]+" ["+str(a)+":"+str(b)+"] "+item["origin"]+
                           (" = "+repr(phrase) if phrase is not None else " (excerpt omitted)"))
    except Exception:
        pass
    return value

def status_events(messages, phase="CLASSIFIER_EVIDENCE"):
    # Existing activity view truncates long strings. Emit short fragments.
    for message in messages[:MAX_EVENTS]:
        if not isinstance(message,str):
            continue
        message=message[:320]
        for i in range(0, len(message), 112):
            yield {"type": "STATUS", "phase": phase, "reason": message[i:i+112]}

def validation_events(check):
    if not isinstance(check, dict):
        return
    state = str(check.get("validationStatus") or check.get("status") or "").upper()
    if state not in ("REJECT", "REJECTED", "FAIL", "FAILED", "INVALID"):
        return
    yield from status_events(["Candidate validator: "+state], "VALIDATION_EVIDENCE")
    reasons = check.get("validationReasons") or check.get("reasons") or []
    if isinstance(reasons, str):
        reasons = [reasons]
    if not isinstance(reasons, (list,tuple)):
        return
    for reason in reasons[:12]:
        if isinstance(reason,str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,80}",reason):
            message = "Validator rule: "+reason
        elif isinstance(reason,dict):
            message = "Validator rule: "+ident(reason.get("code") or reason.get("rule"))
            span = reason.get("span")
            if isinstance(span,(list,tuple)) and len(span)==2 and all(type(x) is int and x>=0 for x in span):
                message += "; generated-code span="+str(list(span))
        else:
            # Free-text reasons may contain generated code or credentials.
            # Keep the existing owner-scoped candidate receipt intact.
            message = "Validator returned free-text evidence; see existing candidate-attempt details."
        yield from status_events([message],"VALIDATION_EVIDENCE")

def observe_events(events):
    """Central coverage for every emitted route/validation event.

    Preserve original event identity and ordering; add evidence only. Existing
    status phases that lack classifier receipts are explicitly marked as such.
    This is NOT a claim that all silent branches are instrumented.
    """
    known = {"ROUTE_DECISION","CLASSIFIER_EVIDENCE","VALIDATION_EVIDENCE","ROUTE_EVIDENCE_GAP"}
    seen = set()
    for event in events:
        if isinstance(event,dict):
            kind = event.get("type")
            phase = event.get("phase")
            if kind=="STATUS" and isinstance(phase,str) and phase not in known:
                if re.search(r"(?:^|_)(?:ROUTE|ROUTED|FALLBACK|INTENT|MUSIC)(?:_|$)",phase) and re.fullmatch(r"[A-Z0-9_]{1,60}",phase) and phase not in seen and len(seen)<20:
                    seen.add(phase)
                    yield from status_events(["Workflow event: "+phase+"; trigger evidence requires its original classifier receipt."],"ROUTE_EVIDENCE_GAP")
            if kind=="CANDIDATE_ATTEMPT":
                yield from validation_events(event.get("attempt") or event)
        yield event

def _layout(source):
    raw=source.encode()
    offsets=[0]
    for line in source.splitlines(keepends=True):
        offsets.append(offsets[-1]+len(line.encode()))
    def span(node):
        return offsets[node.lineno-1]+node.col_offset, offsets[node.end_lineno-1]+node.end_col_offset
    return raw,offsets,span

def _apply(source, edits):
    raw=source.encode()
    limit=len(raw)
    for a,b,data in sorted(edits,key=lambda e:(e[0],e[1]),reverse=True):
        if b>limit or a>b:
            raise ValueError("CLASSIFIER_PATCH_OVERLAP")
        raw=raw[:a]+data+raw[b:]
        limit=a
    result=raw.decode()
    compile(result,"<route-evidence-patch>","exec")
    return result

def _import(tree,offsets,imports):
    pos=0
    if tree.body and isinstance(tree.body[0],ast.Expr) and isinstance(tree.body[0].value,ast.Constant) and isinstance(tree.body[0].value.value,str):
        pos=tree.body[0].end_lineno
    for node in tree.body:
        if isinstance(node,ast.ImportFrom) and node.module=="__future__":
            pos=max(pos,node.end_lineno)
    p=offsets[pos]
    return p,p,("\n# "+MARK+"\nfrom swrlz_classifier_receipts import "+imports+"\n").encode()

def _name(call):
    if isinstance(call.func,ast.Name):
        return call.func.id
    if isinstance(call.func,ast.Attribute):
        return call.func.attr
    return ""

def _origin(call):
    if call.args:
        arg=call.args[0]
    else:
        arg=next((k.value for k in call.keywords if k.arg in ("prompt","text","response","answer")),None)
    if isinstance(arg,ast.Name):
        n=arg.id.casefold()
        if n in ("prompt","user_prompt","user_text"):
            return "user_prompt"
        if n in ("response","answer","response_text","assistant_text","generated_response","generated_text","final_answer"):
            return "assistant_response"
        if n in ("candidate","candidate_text","code","source_code"):
            return "generated_code"
        if n in ("history","messages","prior_message"):
            return "history"
        if n in ("tool_result","tool_output","online_result"):
            return "tool_result"
    return "derived_input"

def patch_match_sites(source, module, only=None):
    """Observe regex calls in known classifier modules, only during a scope."""
    if MARK+"_MATCHES" in source:
        return source,0
    tree=ast.parse(source); raw,off,span=_layout(source); edits=[]
    parents={child:p for p in ast.walk(tree) for child in ast.iter_child_nodes(p)}
    def is_match(node):
        return isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in ("search","match","fullmatch")
    def is_member(node):
        return isinstance(node,ast.Compare) and len(node.ops)==1 and isinstance(node.ops[0],(ast.In,ast.NotIn))
    for node in ast.walk(tree):
        if not (is_match(node) or is_member(node)):
            continue
        cur=node; fn=None; nested=False
        while cur in parents:
            cur=parents[cur]
            if is_match(cur) or is_member(cur):
                nested=True
                break
            if isinstance(cur,(ast.FunctionDef,ast.AsyncFunctionDef)):
                fn=cur.name
                break
        if not fn or nested or (only is not None and fn not in only):
            continue
        a,b=span(node)
        site=module+"."+fn+":"+str(node.lineno)
        if is_match(node):
            replacement=b"_swrlz_match(("+raw[a:b]+b"), "+repr(site).encode()+b")"
        else:
            x,y=span(node.left);u,v=span(node.comparators[0])
            replacement=b"_swrlz_contains(("+raw[x:y]+b"), ("+raw[u:v]+b"), "+repr(isinstance(node.ops[0],ast.NotIn)).encode()+b", "+repr(site).encode()+b")"
        edits.append((a,b,replacement))
    count=len(edits)
    if not count:
        return source,0
    a,b,data=_import(tree,off,"observe_match as _swrlz_match, observe_contains as _swrlz_contains")
    edits.append((a,b,data.replace(MARK.encode(),(MARK+"_MATCHES").encode())))
    return _apply(source,edits),count

def patch_generator(source, functions, module):
    """Instrument actual classifier assignments inside existing generators."""
    if MARK+"_GENERATOR" in source:
        return source,{"calls":0,"musicBranches":0}
    tree=ast.parse(source);raw,off,span=_layout(source);edits=[];calls=music_branches=0
    for fn in tree.body:
        if not isinstance(fn,ast.FunctionDef) or fn.name not in functions:
            continue
        if not any(isinstance(n,(ast.Yield,ast.YieldFrom)) for n in ast.walk(fn)):
            continue
        parents={child:p for p in ast.walk(fn) for child in ast.iter_child_nodes(p)}
        for node in ast.walk(fn):
            if not isinstance(node,(ast.Assign,ast.AnnAssign)):
                continue
            cur=node
            while cur in parents:
                cur=parents[cur]
                if isinstance(cur,(ast.FunctionDef,ast.AsyncFunctionDef,ast.Lambda)):
                    break
            if cur is not fn or node.value is None:
                continue
            a,b=span(node)
            # Only standalone assignment statements; skip inline suites.
            line=source.splitlines()[node.lineno-1]
            if line[:node.col_offset].strip():
                continue
            targets=[n for n in ast.walk(node.value) if isinstance(n,ast.Call) and _name(n) in CLASSIFIERS]
            if not targets:
                continue
            # Nested call expressions would overlap. Observe the outer decision.
            for call in targets:
                c=call; nested=False
                while c in parents and parents[c] is not node:
                    c=parents[c]
                    if c in targets:
                        nested=True
                        break
                if nested:
                    continue
                x,y=span(call)
                args=[ast.unparse(call.func),"_swrlz_pending",repr(CLASSIFIERS[_name(call)]),repr(_origin(call))]
                args += [ast.unparse(i) for i in call.args]
                args += [(k.arg+"="+ast.unparse(k.value) if k.arg else "**"+ast.unparse(k.value)) for k in call.keywords]
                edits.append((x,y,("_swrlz_call("+", ".join(args)+")").encode()))
                calls+=1
            indent=" "*node.col_offset
            edits.append((off[node.lineno-1],off[node.lineno-1],(indent+"_swrlz_pending=[]\n").encode()))
            edits.append((off[node.end_lineno],off[node.end_lineno],(indent+"yield from _swrlz_events(_swrlz_pending)\n").encode()))
        # The observed engine music branch is independent of the policy itself.
        for node in ast.walk(fn):
            if isinstance(node,ast.If):
                condition=ast.unparse(node.test)
                if condition.startswith("music_policy and") and "codingTask" in condition:
                    body=node.body[0]
                    line=source.splitlines()[body.lineno-1]
                    if line[:body.col_offset].strip():
                        continue
                    indent=" "*body.col_offset
                    msg="Music execution branch entered: music_policy truthy and programming codingTask false."
                    edits.append((off[body.lineno-1],off[body.lineno-1],(indent+"yield from _swrlz_events(["+repr(msg)+"])\n").encode()))
                    music_branches+=1
    if not edits:
        return source,{"calls":0,"musicBranches":0}
    # Insertions at a shared statement boundary must emit previous evidence
    # before resetting the next assignment's collector.
    edits.reverse()
    a,b,data=_import(tree,off,"observed_call as _swrlz_call, status_events as _swrlz_events")
    edits.append((a,b,data.replace(MARK.encode(),(MARK+"_GENERATOR").encode())))
    return _apply(source,edits),{"calls":calls,"musicBranches":music_branches}

def patch_station_bridge(source):
    if MARK+"_STATION" in source:
        return source
    tree=ast.parse(source);raw,off,span=_layout(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="_run")
    matches=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and
        any(isinstance(t,ast.Name) and t.id=="event_source" for t in n.targets) and
        isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=="measured_events"]
    if len(matches)!=1:
        raise ValueError("STATION_EVENT_BRIDGE_DRIFT")
    node=matches[0];indent=" "*node.col_offset
    p=off[node.end_lineno]
    a,b,data=_import(tree,off,"observe_events as _swrlz_observe_events, status_events as _swrlz_evidence_events, observed_call as _swrlz_ingress_call")
    edits=[(a,b,data.replace(MARK.encode(),(MARK+"_STATION").encode())),
        (p,p,(indent+"event_source=_swrlz_observe_events(event_source)\n").encode())]
    # Existing ingress receipt patch is live. Enrich its actual classifier calls,
    # retaining its original boolean evaluation order and payload authority.
    send=next((n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=="send"),None)
    ingress_count=0
    if send is not None:
        reset=[n for n in ast.walk(send) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_swrlz_route_trace" for t in n.targets)]
        persist=[n for n in ast.walk(send) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=="payload" and isinstance(t.slice,ast.Constant) and t.slice.value=="_swrlzRouteDecisionTrace" for t in n.targets)]
        if len(reset)!=1 or len(persist)!=1:
            raise ValueError("INGRESS_RECEIPT_ANCHOR_DRIFT")
        lo,hi=reset[0],persist[0]
        p0=off[lo.end_lineno];p1=off[hi.end_lineno]
        prefix=" "*lo.col_offset
        edits.append((p0,p0,(prefix+"_swrlz_ingress_pending=[]\n").encode()))
        edits.append((p1,p1,(" "*hi.col_offset+"payload['_swrlzClassifierEvidence']=_swrlz_ingress_pending[:24]\n").encode()))
        for call in ast.walk(send):
            if not isinstance(call,ast.Call) or not lo.lineno<call.lineno<hi.lineno:
                continue
            name=_name(call)
            if name not in ("is_github_conversation","is_github_command","explicit_repo_request"):
                continue
            x,y=span(call)
            args=[ast.unparse(call.func),"_swrlz_ingress_pending",repr(CLASSIFIERS[name]),repr(_origin(call))]
            args.extend(ast.unparse(v) for v in call.args)
            args.extend((k.arg+"="+ast.unparse(k.value) if k.arg else "**"+ast.unparse(k.value)) for k in call.keywords)
            edits.append((x,y,("_swrlz_ingress_call("+", ".join(args)+")").encode()))
            ingress_count+=1
        if not ingress_count:
            raise ValueError("INGRESS_CLASSIFIER_COVERAGE_MISSING")
        pop=next((n for n in ast.walk(fn) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_route_trace" for t in n.targets)),None)
        if pop is None:
            raise ValueError("WORKER_INGRESS_RECEIPT_DRIFT")
        p2=off[pop.end_lineno]
        worker_indent=" "*pop.col_offset
        edits.append((p2,p2,(worker_indent+"_swrlz_ingress_evidence=payload.pop('_swrlzClassifierEvidence',[])\n").encode()))
        # The previous release already chains the verified ingress trace before
        # the chosen worker. Add our own bounded receipts at that same boundary.
        # Values are generated by the server ingress, not used for decisions.
        p3=off[node.end_lineno]
        edits.append((p3,p3,(indent+"event_source=__import__('itertools').chain(_swrlz_evidence_events(_swrlz_ingress_evidence if isinstance(_swrlz_ingress_evidence,list) else []),event_source)\n").encode()))
    return _apply(source,edits)

def patch_activity(source):
    if MARK in source:
        return source
    anchor="      const activityLabelsV238={"
    if source.count(anchor)!=1:
        raise ValueError("CLASSIFIER_ACTIVITY_ANCHOR_DRIFT")
    return source.replace(anchor,anchor+'\n        // '+MARK+'\n        CLASSIFIER_EVIDENCE:"Classifier evidence",VALIDATION_EVIDENCE:"Validation evidence",ROUTE_EVIDENCE_GAP:"Route evidence coverage",',1)

def selftest():
    import sys
    sys.modules["swrlz_classifier_receipts"]=sys.modules[__name__]
    classifier='''import re
def programming_intent(prompt):
    hit=re.search(r"\\b(?:code|model)\\b",prompt)
    return {"codingTask":bool(hit),"source":"fixture-keyword"}
def music_model_policy(prompt):
    return "music" if re.search(r"\\bsong\\b",prompt) else ""
def creative_music_request(prompt):
    return {"creative":bool(re.search(r"\\bsong\\b",prompt))}
'''
    src,count=patch_match_sites(classifier,"fixture")
    assert count==3
    ns={};exec(src,ns)
    engine='''def generate_events(prompt):
    programming=programming_intent(prompt)
    music_policy=music_model_policy(prompt)
    if music_policy and not programming.get("codingTask"):
        request=creative_music_request(prompt)
    yield {"type":"DELTA","text":str(programming["codingTask"])}
'''
    patched,counts=patch_generator(engine,{"generate_events"},"fixture")
    assert counts=={"calls":3,"musicBranches":1}
    exec(patched,ns)
    ev=list(ns["generate_events"]("Create model"))
    reasons=[e["reason"] for e in ev if e["type"]=="STATUS"]
    assert any("codingTask=True" in x for x in reasons)
    assert any("'model'" in x for x in reasons)
    assert any("Music policy: empty" in x for x in reasons)
    assert ev[-1]["text"]=="True"
    assert all(len(x)<=112 for x in reasons)
    music=list(ns["generate_events"]("Create song"))
    assert any("Music execution branch entered" in e.get("reason","") for e in music)
    assert any("'song'" in e.get("reason","") for e in music)
    match=re.search("cannot search", "I cannot search")
    def fallback(response):
        return observe_match(match,"fixture.fallback:1")
    pending=[]
    assert observed_call(fallback,pending,"search-fallback","assistant_response","I cannot search") is match
    assert any("assistant_response" in x and "'cannot search'" in x for x in pending)
    assert observed_call(lambda prompt: observe_contains("model",prompt,False,"fixture.member:1"),pending,"model-route","user_prompt","Create model")
    assert any("'model'" in x for x in pending)
    private=receipt("fixture","search","user_prompt",evidence_kind="regex-match",match_text="private-account-123")
    assert "matchedText" not in private
    base={"type":"CANDIDATE_ATTEMPT","attempt":{"validationStatus":"REJECT","validationReasons":["syntax_error","arbitrary private text"]}}
    events=list(observe_events([base]))
    assert events[-1] is base
    assert any("syntax_error" in e.get("reason","") for e in events)
    assert not any("arbitrary private text" in e.get("reason","") for e in events)
    station='''def _run():
    event_source=iter([{"type":"STATUS","phase":"CODER_AUTO_ROUTE"}])
    event_source=measured_events(event_source)
    return list(event_source)
'''
    ns={"measured_events":lambda x:x}
    exec(patch_station_bridge(station),ns)
    assert ns["_run"]()[0]["phase"]=="ROUTE_EVIDENCE_GAP"
    assert "CLASSIFIER_EVIDENCE" in patch_activity("      const activityLabelsV238={}")
    print("SWRLZ_CLASSIFIER_EVIDENCE_FIXTURES_OK")

if __name__=="__main__":
    selftest()
