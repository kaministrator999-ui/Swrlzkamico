"""Hash-bound explicit repository dispatch, independent from account default."""
import ast,hashlib
from patch_github_panel import patch_default
GITHUB_SHA="8edc0d839f94168e8885b7cc7533383f709ce86d14828339827c046ab754afad"
STATION_SHA="d120963d6fe517e54039cbb640d5d54cae65d915ba8c94420f4e631d2a991378"

def patch_github(s):
    assert hashlib.sha256(s.encode()).hexdigest()==GITHUB_SHA
    s=patch_default(s)
    t=ast.parse(s)
    # Reuse the verified server identity in the existing event stream, never
    # the owner/repository supplied by a model. Event format copied from
    # the actual existing command_events implementation.
    fn=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=="command_events")
    yields=[n for n in ast.walk(fn) if isinstance(n,ast.Yield) and isinstance(n.value,ast.Dict)]
    def fields(n):return {k.value:v for k,v in zip(n.value.keys,n.value.values) if isinstance(k,ast.Constant)}
    text_event=next(n for n in yields if isinstance(fields(n).get("text"),ast.Name) and fields(n)["text"].id=="report")
    terminal=next(n for n in reversed(fn.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Yield))
    text_repr=ast.unparse(text_event.value)
    term_repr=ast.unparse(terminal.value.value)
    addition="\n\nimport github_repo_request as _repo_request\n"
    addition+="def explicit_repo_request(prompt):\n    return _repo_request.explicit(prompt)\n"
    addition+="\n_original_repo_agent_events = agent_events\n"
    addition+="def agent_events(data, model_generator=None, coder_generator=None):\n"
    addition+="    prompt = str(data.get('prompt') or '')\n"
    addition+="    if explicit_repo_request(prompt):\n"
    addition+="        report, _ = _repo_request.answer(sys.modules[__name__], str(data.get('userId') or ''), prompt)\n"
    addition+="        yield "+text_repr+"\n        yield "+term_repr+"\n        return\n"
    addition+="    yield from _original_repo_agent_events(data, model_generator, coder_generator)\n"
    out=s+addition
    ast.parse(out)
    return out

def patch_station(s):
    assert hashlib.sha256(s.encode()).hexdigest()==STATION_SHA
    t=ast.parse(s)
    send=next(n for n in t.body if isinstance(n,ast.AsyncFunctionDef) and n.name=="send")
    # Locate the existing agent route and copy its verified-session payload
    # construction ahead of all file-action and start routes.
    def contains(n,name):
        return any(isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=="github_connection" and x.attr==name for x in ast.walk(n))
    candidates=[n for n in ast.walk(send) if isinstance(n,ast.If) and contains(n.test,"is_github_command") and any(isinstance(x,ast.Assign) and isinstance(x.value,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=="userId" for k in x.value.keys) for x in n.body)]
    assert len(candidates)==1
    agent=candidates[0]
    chain=next(n for n in ast.walk(send) if isinstance(n,ast.If) and any(isinstance(x,ast.Name) and x.id=="wants_direct_github_test_txt" for x in ast.walk(n.test)))
    lines=s.splitlines(keepends=True)
    line=lines[chain.lineno-1]
    indent=" "*(chain.col_offset)
    body="\n".join(indent+"    "+line for statement in agent.body for line in ast.unparse(statement).splitlines())
    # If the existing chain starts with elif, insert an elif; otherwise if.
    keyword="elif" if line.lstrip().startswith("elif ") else "if"
    assert line.lstrip().startswith(("if ","elif "))
    lines[chain.lineno-1:chain.lineno]=[indent+keyword+" github_connection.explicit_repo_request(prompt):\n",body+"\n",line.replace(keyword+" ","elif ",1)]
    out="".join(lines)
    # Include explicit requests in unavailable-model route exceptions, so
    # repository reads work even when no local model is selected.
    anchor="github_connection.is_start_request(prompt) or github_connection.is_github_command(prompt)"
    assert anchor in out
    out=out.replace(anchor,"github_connection.explicit_repo_request(prompt) or "+anchor)
    ast.parse(out)
    return out
