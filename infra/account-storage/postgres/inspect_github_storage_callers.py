#!/usr/bin/env python3
"""Inspect exact GitHub OAuth interface identifiers and call sites, never values."""
import ast,hashlib,json,re
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
SOURCE=ROOT/"github_connection.py"
assert SOURCE.is_file() and not SOURCE.is_symlink()
raw=SOURCE.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="bc9e44f8165ad6afb7f9917396e0150f1d7df7fa80a506a64b0d621df464bf03"
tree=ast.parse(raw)
def field(x):
    return x.value if isinstance(x,ast.Constant) and isinstance(x.value,str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,100}",x.value) else None
def info(fn):
    keys=set()
    for n in ast.walk(fn):
        if isinstance(n,ast.Dict):
            keys.update(k for k in map(field,n.keys) if k)
        elif isinstance(n,ast.Subscript):
            k=field(n.slice)
            if k: keys.add(k)
        elif isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="get" and n.args:
            k=field(n.args[0])
            if k: keys.add(k)
    return sorted(keys)
for n in tree.body:
    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
        calls=[]
        for call in ast.walk(n):
            if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id in {"_redis","_config","_settings","_load","_save","_user_key","_state_key"}:
                calls.append({"name":call.func.id,"argc":len(call.args),"verb":field(call.args[1]) if call.func.id=="_redis" and len(call.args)>1 else None})
        if calls or n.name in {"status","_settings","_config","_load","_save","start","callback","disconnect"}:
            print("GITHUB_INTERNAL",json.dumps({"fn":n.name,"fields":info(n),"calls":calls}))
    elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="_CONFIG_KEYS" for t in n.targets):
        assert isinstance(n.value,ast.Dict)
        print("GITHUB_CONFIG_FIELDS",json.dumps([field(k) for k in n.value.keys]))
for p in sorted(ROOT.glob("*.py")):
    if p==SOURCE or p.name.startswith("test_"): continue
    assert p.resolve().is_relative_to(ROOT.resolve()) and p.stat().st_size<5000000
    t=ast.parse(p.read_bytes())
    names=set()
    direct=set()
    for n in ast.walk(t):
        if isinstance(n,ast.Import):
            names.update(a.asname or a.name for a in n.names if a.name=="github_connection")
        elif isinstance(n,ast.ImportFrom) and n.module=="github_connection":
            direct.update(a.name for a in n.names)
    attrs={n.attr for n in ast.walk(t) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in names}
    if direct or attrs: print("GITHUB_EXTERNAL",p.name,json.dumps(sorted(direct|attrs)))
print("SWRLZ_GITHUB_STORAGE_CALLERS_OK")
