"""Route decision evidence, not model-generated explanations.

Candidate for the source-pinned OVH Station ingress. Instrument existing
boolean selection tests without changing their order, short circuit behavior,
authorization, or selection result. No raw prompts or credentials in receipts.
"""
import ast
import hashlib

VERSION="swrlz-route-receipt-v1"
KEY="_swrlzRouteDecisionTrace"
# Identifiers observed in the live Station AST inspection (#536).
RULES={
    "project_work_registry.is_overlap_question":"PROJECT_OVERLAP",
    "github_report_explain_v236.is_report_request":"GITHUB_REPORT",
    "github_connection.explicit_repo_request":"GITHUB_EXPLICIT",
    "wants_direct_github_test_txt":"GITHUB_TEST_FILE",
    "github_chat_files.is_file_action":"GITHUB_FILE_ACTION",
    "github_chat_files.has_pending":"GITHUB_PENDING",
    "github_chat_files.is_reply":"GITHUB_REPLY",
    "github_chat_files.is_new_name_reply":"GITHUB_NEW_NAME",
    "wants_github_text_file_creation":"GITHUB_TEXT_CREATION",
    "github_connection.is_start_request":"GITHUB_START",
    "github_connection.is_github_command":"GITHUB_COMMAND",
    "github_connection.is_github_conversation":"GITHUB_CONTINUATION",
    "github_connection.forge_project_tools_v213.is_conversation":"FORGE_PROJECT_CONVERSATION",
    "github_connection.read_inference.classify_read":"GITHUB_READ_INFERENCE",
    "github_connection.source_specialist.parse":"GITHUB_SOURCE_SPECIALIST",
    "github_connection._implicit_repo_command":"GITHUB_IMPLICIT",
    "github_connection.ambiguous_topic_reply":"GITHUB_AMBIGUOUS",
}
MAX_RULES=64

def record(value,trace,rule):
    """Called only where the original expression is used as a truth test."""
    result=bool(value)
    if len(trace)<MAX_RULES:trace.append({"rule":rule,"matched":result})
    return result

def summarize(trace):
    return {"schema":VERSION,"decisions":[dict(x) for x in trace[:MAX_RULES]],
            "matchedRules":[x["rule"] for x in trace[:MAX_RULES] if x["matched"]]}


def record_text_match(match, trace, rule, *, origin, source_id, private_view=False):
    """Observe the existing regex result, never rerun a matcher on different text.

    Call at the predicate's actual match site with its original Match or None.
    Return the identical object, retaining capture groups and caller behavior.
    Offsets refer to the exact input passed to the original matcher (including
    any normalization). Only an authorized, request-scoped private view may
    include the matched words. Do not write that private view to server logs.
    """
    if origin not in ("user_prompt","assistant_response","history","tool_result","generated_code"):
        raise ValueError("UNKNOWN_MATCH_ORIGIN")
    if len(trace)>=MAX_RULES:
        return match
    row={"rule":rule,"matched":match is not None,"origin":origin,"sourceId":source_id}
    if match is not None:
        start,end=match.span()
        row["span"]=[start,end]
        row["spanUnit"]="unicode_codepoint"
        if private_view:
            row["matchedText"]=match.group(0)[:160]
            row["truncated"]=end-start>160
    trace.append(row)
    return match

def public_trace(trace):
    """Log-safe projection; omit snippets and private message references."""
    allowed=("rule","matched","origin","span","spanUnit")
    return [{k:row[k] for k in allowed if k in row} for row in trace[:MAX_RULES]]

def patch_station(source, expected_sha=None, live=False):
    if expected_sha and hashlib.sha256(source.encode()).hexdigest()!=expected_sha:
        raise ValueError("STATION_ROUTE_RECEIPT_SOURCE_DRIFT")
    if "# SWRLZ_ROUTE_RECEIPT_V1" in source:return source
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=="send")
    roots=[n for n in ast.walk(fn) if isinstance(n,ast.If) and ast.unparse(n.test)=="project_work_registry.is_overlap_question(prompt)"]
    if len(roots)!=1:raise ValueError("ROUTE_CHAIN_DRIFT")
    root=roots[0]
    # Walk only the observed route-selection if/elif chain. Wrap known
    # predicates only in boolean contexts; do not instrument authorization.
    edits=[]
    lines=source.splitlines(keepends=True)
    raw=source.encode()
    offsets=[0]
    for line in lines:offsets.append(offsets[-1]+len(line.encode()))
    def span(n):return offsets[n.lineno-1]+n.col_offset,offsets[n.end_lineno-1]+n.end_col_offset
    count=0
    def wrapped(n,rule):
        return ast.Call(func=ast.Name(id="_swrlz_route_record",ctx=ast.Load()),
                        args=[n,ast.Name(id="_swrlz_route_trace",ctx=ast.Load()),ast.Constant(rule)],keywords=[])
    def walk_test(n):
        nonlocal count
        if isinstance(n,ast.BoolOp):
            n.values=[walk_test(child) for child in n.values]
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):
            n.operand=walk_test(n.operand)
        elif isinstance(n,ast.Call):
            rule=RULES.get(ast.unparse(n.func))
            if rule:
                count+=1
                return wrapped(n,rule)
        return n
    current=root
    index=0
    while True:
        index+=1
        a,b=span(current.test)
        test=ast.parse(ast.unparse(current.test),mode="eval").body
        first_rule=next((RULES[ast.unparse(n.func)] for n in ast.walk(test)
                         if isinstance(n,ast.Call) and ast.unparse(n.func) in RULES),None)
        if first_rule:
            test=wrapped(walk_test(test),"BRANCH_"+str(index)+"_"+first_rule)
            edits.append((a,b,ast.unparse(test).encode()))
        if len(current.orelse)==1 and isinstance(current.orelse[0],ast.If):
            current=current.orelse[0]
        else:break
    if count<8:raise ValueError("ROUTE_PREDICATE_COVERAGE_DRIFT")
    # Insert before chain and append a fixed metadata receipt after the chain.
    # The helper never changes the predicate's boolean result.
    indent=b" "*root.col_offset
    start=offsets[root.lineno-1]
    end=offsets[root.end_lineno]
    edits.extend([(start,start,indent+b"# SWRLZ_ROUTE_RECEIPT_V1\n"+indent+b"_swrlz_route_trace = []\n"),
                  (end,end,indent+(b"payload['_swrlzRouteDecisionTrace'] = _swrlz_route_trace\n" if live else b"print('SWRLZ_ROUTE_DECISION '+__import__('json').dumps({'schema':'swrlz-route-receipt-v1','decisions':_swrlz_route_trace},separators=(',',':')),flush=True)\n"))])
    # Add helper before the actual send definition, retaining all preceding
    # module declarations. Use fixed safe metadata only, never payload text.
    # Local function definition avoids modifying the module's import contract.
    helper=(indent+b"def _swrlz_route_record(value, trace, rule):\n"+indent+b"    result=bool(value)\n"+indent+b"    if len(trace)<64: trace.append({'rule':rule,'matched':result})\n"+indent+b"    return result\n")
    edits[-2]=(start,start,helper+edits[-2][2])
    for a,b,replacement in sorted(edits,reverse=True):raw=raw[:a]+replacement+raw[b:]
    result=raw.decode()
    ast.parse(result)
    return patch_station_events(result) if live else result


def patch_station_events(source):
    """Emit the receipt through the existing request-owned status stream."""
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="_run")
    anchors=[n for n in ast.walk(fn) if isinstance(n,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id=="event_source" for t in n.targets)
             and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name)
             and n.value.func.id=="measured_events"]
    if len(anchors)!=1:raise ValueError("STATION_MEASURED_EVENTS_DRIFT")
    n=anchors[0];lines=source.splitlines(keepends=True);indent=" "*n.col_offset
    # Trace the worker's actual source assignment as well as ingress predicates.
    # This includes early direct-response branches that never enter inference.
    parent={child:p for p in ast.walk(fn) for child in ast.iter_child_nodes(p)}
    class SafeCondition(ast.NodeTransformer):
        def visit_Constant(self,node):
            if isinstance(node.value,str):
                v=node.value
                if not (v in ("type","reason","700m","coder","stock") or
                        __import__("re").fullmatch(r"(?:github|forge|native|model|programming|source|artifact|project|stage|lock|intent|request|prompt|coding|repo|read|write|editor|workspace)[A-Za-z0-9_]{0,55}",v,__import__("re").I)):
                    return ast.copy_location(ast.Constant("<literal>"),node)
            elif isinstance(node.value,bytes):
                return ast.copy_location(ast.Constant("<literal>"),node)
            return node
    edits=[]
    for a in ast.walk(fn):
        if not isinstance(a,ast.Assign) or a.lineno>=n.lineno or not any(isinstance(t,ast.Name) and t.id=="event_source" for t in a.targets):
            continue
        if isinstance(a.value,ast.Call) and isinstance(a.value.func,ast.Name) and a.value.func.id in ("chain","measured_events"):
            continue
        cur=a;conds=[]
        while cur in parent and parent[cur] is not fn:
            p=parent[cur]
            if isinstance(p,ast.If):
                test=ast.unparse(SafeCondition().visit(ast.parse(ast.unparse(p.test),mode="eval").body))
                conds.append(("true " if cur in p.body else "false " if cur in p.orelse else "test ")+test[:240])
            cur=p
            if len(conds)>=3:break
        label="worker assignment L"+str(a.lineno)+": "+(" / ".join(conds) if conds else "unconditional")
        edits.append((a.end_lineno," "*a.col_offset+"_swrlz_worker_route="+repr(label[:600])+"\n"))

    body="""# SWRLZ_ROUTE_STATUS_V1
_route_trace=payload.pop('_swrlzRouteDecisionTrace',[])
_route_names=ROUTE_RULE_NAMES
_route_clean=[]
if isinstance(_route_trace,list):
    for _entry in _route_trace[:64]:
        if not isinstance(_entry,dict):continue
        _name=_entry.get('rule')
        _matched=_entry.get('matched')
        if isinstance(_name,str) and _name in _route_names and type(_matched) is bool:
            _route_clean.append((_name,_matched))
_route_winner=next((k for k,v in _route_clean if v and k.startswith('BRANCH_')), 'NO_INSTRUMENTED_BRANCH')
_route_matched=', '.join(k for k,v in _route_clean if v and not k.startswith('BRANCH_')) or 'none recorded'
_route_worker=str(locals().get('_swrlz_worker_route','worker source not instrumented'))
# The existing Station status projection caps reasons at 240 characters.
# Emit the decisive evidence first and split detail across bounded events.
_route_messages=[
    'Ingress: '+_route_winner+'; matched: '+_route_matched,
    _route_worker,
]
_route_detail=', '.join(k+'='+('true' if v else 'false') for k,v in _route_clean)
if _route_detail:
    _route_messages.append('Evaluated: '+_route_detail)
_route_events=[]
for _route_message in _route_messages:
    for _offset in range(0,len(_route_message),180):
        _route_events.append({'type':'STATUS','phase':'ROUTE_DECISION','reason':_route_message[_offset:_offset+180]})
event_source=__import__('itertools').chain(_route_events,event_source)
"""
    names=set(RULES.values())|{"BRANCH_"+str(i)+"_"+r for i in range(1,33) for r in RULES.values()}
    body=body.replace("ROUTE_RULE_NAMES",repr(sorted(names)))
    edits.append((n.lineno-1,"".join(indent+line+"\n" for line in body.splitlines())))
    # At a shared boundary, the selected assignment receipt must precede emission.
    for i,insert in sorted(reversed(edits),key=lambda x:x[0],reverse=True):
        lines[i:i]=[insert]
    result="".join(lines);ast.parse(result);return result


def patch_model_router(source,expected_sha=None):
    if "SWRLZ_CODER_ROUTE_RECEIPT_V1" in source:return source
    if expected_sha and hashlib.sha256(source.encode()).hexdigest()!=expected_sha:
        raise ValueError("MODEL_ROUTER_RECEIPT_SOURCE_DRIFT")
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="dispatch")
    if not any(isinstance(n,(ast.Yield,ast.YieldFrom)) for n in ast.walk(fn)):
        raise ValueError("ROUTER_NOT_GENERATOR")
    matches=[n for n in ast.walk(fn) if isinstance(n,ast.If)
             and any(isinstance(x,ast.Assign) and ast.unparse(x)=="model_id = 'coder'" for x in n.body)
             and "intent.get('codingTask')" in ast.unparse(n.test)]
    if len(matches)!=1:raise ValueError("CODER_AUTO_ROUTE_DRIFT")
    assignment=next(x for x in matches[0].body if isinstance(x,ast.Assign) and ast.unparse(x)=="model_id = 'coder'")
    lines=source.splitlines(keepends=True);indent=" "*assignment.col_offset
    lines[assignment.lineno-1:assignment.lineno-1]=[
        indent+"# SWRLZ_CODER_ROUTE_RECEIPT_V1\n",
        indent+"yield {'type':'STATUS','phase':'ROUTE_DECISION','reason':'Origin: programming classifier; route: coder; rule: codingTask=true and eligible model; literal match unavailable.'}\n"]
    result="".join(lines);ast.parse(result);return result

def patch_activity(source):
    """Label the existing reason-carrying status without altering its data path."""
    if "SWRLZ_ROUTE_ACTIVITY_V1" in source:return source
    anchor="      const activityLabelsV238={"
    if source.count(anchor)!=1:raise ValueError("ROUTE_ACTIVITY_ANCHOR_DRIFT")
    return source.replace(anchor,anchor+'\n        // SWRLZ_ROUTE_ACTIVITY_V1\n        ROUTE_DECISION:"Routing decision",',1)

if __name__=="__main__":
    calls=[]
    trace=[]
    def predicate(name,result):
        calls.append(name)
        return result
    assert record(predicate("first",False),trace,"FIRST") or record(predicate("second",True),trace,"SECOND") or record(predicate("unreached",True),trace,"UNREACHED")
    assert calls==["first","second"]
    assert summarize(trace)["matchedRules"]==["SECOND"]
    assert trace==[{"rule":"FIRST","matched":False},{"rule":"SECOND","matched":True}]
    # Compile and execute the actual patch on a representative route chain.
    import asyncio,contextlib,io,json
    from types import SimpleNamespace
    fixture="""async def send(prompt):
    if project_work_registry.is_overlap_question(prompt):
        selected='overlap'
    elif github_report_explain_v236.is_report_request(prompt):
        selected='report'
    elif github_connection.explicit_repo_request(prompt):
        selected='explicit'
    elif wants_direct_github_test_txt(prompt):
        selected='test'
    elif github_chat_files.is_file_action(prompt, None, []) or github_chat_files.has_pending(None,None) and github_chat_files.is_reply(prompt):
        selected='file'
    elif wants_github_text_file_creation(prompt):
        selected='text'
    elif github_connection.is_start_request(prompt):
        selected='start'
    else:
        selected='normal'
    return selected
"""
    def run(source):
        evaluated=[]
        def check(name,answer=False):
            def call(*args):
                evaluated.append(name)
                return answer
            return call
        ns={
            "project_work_registry":SimpleNamespace(is_overlap_question=check("overlap")),
            "github_report_explain_v236":SimpleNamespace(is_report_request=check("report")),
            "github_connection":SimpleNamespace(explicit_repo_request=check("explicit"),is_start_request=check("start")),
            "wants_direct_github_test_txt":check("test"),
            "github_chat_files":SimpleNamespace(is_file_action=check("file"),has_pending=check("pending",True),is_reply=check("reply")),
            "wants_github_text_file_creation":check("text",True),
        }
        exec(compile(source,"<route fixture>","exec"),ns)
        out=io.StringIO()
        with contextlib.redirect_stdout(out):result=asyncio.run(ns["send"]("synthetic"))
        return result,evaluated,out.getvalue()
    patched=patch_station(fixture)
    assert patch_station(patched)==patched
    original=run(fixture);observed=run(patched)
    assert original[:2]==observed[:2]
    assert observed[0]=="text"
    receipt=json.loads(observed[2].split(" ",1)[1])
    assert any(x["rule"].startswith("BRANCH_") and x["rule"].endswith("GITHUB_TEXT_CREATION") and x["matched"] for x in receipt["decisions"])
    assert not any(x["rule"]=="GITHUB_START" for x in receipt["decisions"])
    import re
    response="I cannot search the internet directly."
    match=re.search(r"cannot search the internet",response)
    output_trace=[]
    same=record_text_match(match,output_trace,"SEARCH_FALLBACK",
                           origin="assistant_response",source_id="synthetic-response-1",private_view=True)
    assert same is match
    assert response[slice(*output_trace[0]["span"])]==output_trace[0]["matchedText"]
    assert output_trace[0]["matchedText"]=="cannot search the internet"
    assert "matchedText" not in public_trace(output_trace)[0]
    assert "sourceId" not in public_trace(output_trace)[0]
    assert record_text_match(None,output_trace,"OTHER",origin="assistant_response",source_id="synthetic-response-1") is None
    assert output_trace[-1]["matched"] is False
    # Live fixture: preserve dispatch and expose the actual receipt via status.
    live_fixture=fixture.replace("    if project_work_registry", "    payload={}\n    if project_work_registry").replace("    return selected", "    return selected,payload")
    live_fixture+="\ndef _run(payload):\n    event_source=iter([{'type':'DELTA','text':'ok'}])\n    event_source=measured_events(event_source)\n    return list(event_source)\n"
    live_patched=patch_station(live_fixture,live=True)
    assert "SWRLZ_ROUTE_STATUS_V1" in live_patched
    assert patch_station(live_patched,live=True)==live_patched
    ns={"measured_events":lambda events:events}
    exec(compile(live_patched,"<live route fixture>","exec"),ns)
    ev=ns["_run"]({"_swrlzRouteDecisionTrace":[{"rule":"BRANCH_6_GITHUB_TEXT_CREATION","matched":True}]})
    assert ev[0]["phase"]=="ROUTE_DECISION" and "GITHUB_TEXT_CREATION" in ev[0]["reason"] and ev[-1]["text"]=="ok"
    assert any("worker assignment L" in e.get("reason","") for e in ev)
    assert all(len(e.get("reason",""))<=180 for e in ev)
    assert any("Evaluated:" in e.get("reason","") for e in ev)
    assert 'ROUTE_DECISION:"Routing decision"' in patch_activity("      const activityLabelsV238={}")
    router_fixture="def dispatch(model_id,payload):\n    intent=payload\n    if intent.get('codingTask') and model_id in ('700m','coder'):\n        model_id='coder'\n    yield {'type':'DELTA','text':model_id}\n"
    router=patch_model_router(router_fixture)
    assert patch_model_router(router)==router
    ns={}
    exec(compile(router,"<router fixture>","exec"),ns)
    assert list(ns["dispatch"]("700m",{"codingTask":True}))[0]["phase"]=="ROUTE_DECISION"
    assert list(ns["dispatch"]("700m",{"codingTask":False}))==[{"type":"DELTA","text":"700m"}]
    print("SWRLZ_ROUTE_RECEIPT_TEXT_SPAN_FIXTURE_OK")
    print("SWRLZ_ROUTE_RECEIPT_BOOLEAN_FIXTURE_OK")
