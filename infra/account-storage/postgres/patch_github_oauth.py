"""Hash-bound patch of the existing GitHub OAuth storage boundary."""
import ast
import hashlib

EXPECTED="bc9e44f8165ad6afb7f9917396e0150f1d7df7fa80a506a64b0d621df464bf03"
IMPORT="import github_oauth_runtime as _pg_oauth"
FIELDS=("client","secret","callback")

def functions(src):
    return {n.name:n for n in ast.parse(src).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

def patch_source(src,verify_hash=True):
    if verify_hash and hashlib.sha256(src.encode()).hexdigest()!=EXPECTED:
        raise ValueError("GitHub OAuth live source drift")
    assert IMPORT not in src
    funcs=functions(src)
    replacements={
      "_config": "def _config():\n    return _pg_oauth.oauth_config(_pg_oauth.oauth_settings(_settings()))\n",
      "_load": "def _load(c, user_id):\n    return _pg_oauth.load(user_id)\n",
    }
    save=funcs["_save"]
    payload=save.body[0]
    assert isinstance(payload,ast.Assign) and isinstance(payload.targets[0],ast.Name) and payload.targets[0].id=="payload"
    keys=[k.value for k in payload.value.keys]
    assert set(keys)=={"owner","token","githubId","login","repo","scopes","connectedAt"}
    replacements["_save"]="def _save(c, user_id, item):\n    "+ast.unparse(payload)+"\n    return _pg_oauth.save(user_id, payload)\n"
    # Replace only the expected Redis operations within the three reviewed
    # OAuth route bodies; preserve decorators, PKCE, cookies and access checks.
    route_changes={
      "start":("_redis(c, 'SET', _state_key(state), json.dumps(one_time), 'EX', 600, 'NX')","_pg_oauth.save_state(user_id, state, one_time)"),
      "callback":("_redis(c, 'GETDEL', _state_key(state))","_pg_oauth.consume_state_json(user_id, state)"),
      "disconnect":("_redis(c, 'DEL', _user_key(user_id))","_pg_oauth.disconnect(user_id)"),
    }
    class RoutePatch(ast.NodeTransformer):
        def __init__(self,old,new): self.old=ast.parse(old,mode="eval").body;self.new=ast.parse(new,mode="eval").body;self.n=0
        def visit_Call(self,n):
            if ast.dump(n)==ast.dump(self.old):
                self.n+=1;return ast.copy_location(self.new,n)
            return self.generic_visit(n)
    # AST coordinates are byte offsets, not Unicode character offsets.
    lines=src.encode().splitlines(keepends=True)
    def span(n):
        return sum(map(len,lines[:n.lineno-1]))+n.col_offset,sum(map(len,lines[:n.end_lineno-1]))+n.end_col_offset
    edits=[]
    for name,replacement in replacements.items():
        n=funcs[name]
        assert not n.decorator_list
        a,b=span(n);edits.append((a,b,replacement.rstrip().encode()))
    for name,(old,new) in route_changes.items():
        node=funcs[name]
        target=ast.parse(old,mode="eval").body
        matches=[n for n in ast.walk(node) if isinstance(n,ast.Call) and ast.dump(n)==ast.dump(target)]
        assert len(matches)==1,"Unexpected OAuth call: "+name
        a,b=span(matches[0]);edits.append((a,b,new.encode()))
    # status must no longer report old Redis and Fernet configuration as
    # required. Do not change the legacy _settings() or _CONFIG_KEYS map.
    node=funcs["status"]
    matches=[n for n in ast.walk(node) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="_settings"]
    assert len(matches)==1
    a,b=span(matches[0]);edits.append((a,b,b"_pg_oauth.oauth_settings(_settings())"))
    missing=[n for n in ast.walk(node) if isinstance(n,ast.ListComp) and any(isinstance(c,ast.Name) and c.id=="_CONFIG_KEYS" for c in ast.walk(n))]
    assert len(missing)==1
    a,b=span(missing[0]);edits.append((a,b,b"[name for field, name in _CONFIG_KEYS.items() if field in ('client','secret','callback') and not settings[field]]"))
    # Preserve legacy Redis callers and report a safe failure for old
    # approval/memory features when Redis is not actually configured.
    redis=funcs["_redis"]
    first=redis.body[0]
    assert not isinstance(first,ast.Expr),"Unexpected Redis docstring"
    a,_=span(first)
    edits.append((a,a,b'if not c.get("redis") or not c.get("redis_token"):\n        raise HTTPException(503,"LEGACY_REDIS_STORAGE_UNAVAILABLE")\n    '))
    raw=src.encode()
    for a,b,value in sorted(edits,reverse=True): raw=raw[:a]+value+raw[b:]
    # Insert import after module docstring and any __future__ imports.
    out=raw.decode()
    t=ast.parse(out)
    pos=0
    for i,n in enumerate(t.body):
        if (i==0 and isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str)) or isinstance(n,ast.ImportFrom) and n.module=="__future__":
            pos=n.end_lineno
        else: break
    rows=out.splitlines(keepends=True);rows.insert(pos,IMPORT+"\n")
    out="".join(rows);ast.parse(out)
    return out
