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

def patch_station(source, expected_sha=None):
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
    def walk_test(n):
        if isinstance(n,ast.BoolOp):
            for child in n.values:walk_test(child)
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.Not):
            walk_test(n.operand)
        elif isinstance(n,ast.Call):
            rule=RULES.get(ast.unparse(n.func))
            if rule:
                a,b=span(n)
                edits.append((a,b,b"_swrlz_route_record(("+raw[a:b]+b"), _swrlz_route_trace, "+repr(rule).encode()+b")"))
    current=root
    while True:
        walk_test(current.test)
        if len(current.orelse)==1 and isinstance(current.orelse[0],ast.If):
            current=current.orelse[0]
        else:break
    if len(edits)<8:raise ValueError("ROUTE_PREDICATE_COVERAGE_DRIFT")
    # Insert before chain and append a fixed metadata receipt after the chain.
    # The helper never changes the predicate's boolean result.
    indent=b" "*root.col_offset
    start=offsets[root.lineno-1]
    end=offsets[root.end_lineno]
    edits.extend([(start,start,indent+b"# SWRLZ_ROUTE_RECEIPT_V1\n"+indent+b"_swrlz_route_trace = []\n"),
                  (end,end,indent+b"print('SWRLZ_ROUTE_DECISION '+__import__('json').dumps({'schema':'swrlz-route-receipt-v1','decisions':_swrlz_route_trace},separators=(',',':')),flush=True)\n")])
    # Add helper before the actual send definition, retaining all preceding
    # module declarations. Use fixed safe metadata only, never payload text.
    # Local function definition avoids modifying the module's import contract.
    helper=(indent+b"def _swrlz_route_record(value, trace, rule):\n"+indent+b"    result=bool(value)\n"+indent+b"    if len(trace)<64: trace.append({'rule':rule,'matched':result})\n"+indent+b"    return result\n")
    edits[-2]=(start,start,helper+edits[-2][2])
    for a,b,replacement in sorted(edits,reverse=True):raw=raw[:a]+replacement+raw[b:]
    result=raw.decode()
    ast.parse(result)
    return result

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
    print("SWRLZ_ROUTE_RECEIPT_BOOLEAN_FIXTURE_OK")
