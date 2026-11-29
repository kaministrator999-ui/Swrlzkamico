#!/usr/bin/env python3
"""Bounded static inspection of repository routing and account panel. No live credentials."""
import ast,hashlib,re
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
ui=ROOT/"chat/§wyrlz/index.html"
raw=ui.read_bytes()
assert len(raw)<5_000_000
print("REPO_UI_SHA",hashlib.sha256(raw).hexdigest())
s=raw.decode()
# Only static UI lines mentioning GitHub controls, their bindings and handlers.
for i,line in enumerate(s.splitlines(),1):
    if re.search(r"(?i)github|ghRepo|ghAccess|Read §tart|Actions guide|Project guide|Starter packs|Check permissions|Use repository",line):
        if len(line)>1800: continue
        if re.search(r"(?i)(?:gh[pousr]_|github_pat_|client_secret\s*[:=]|password\s*[:=])",line):continue
        print("REPO_UI",i,line)
# Report focused routing functions. Mask literal strings except known routing
# vocabulary and identifier/path-like strings needed for repository resolution.
safe=set("""repo userId repository repositories full_name fullName token owner user id login access allowed read write reason branch default_branch defaultBranch text prompt command path sha kind type google: GET POST read_repository public_repo private linked configured scope scopes github githubContext github_context selectedRepo defaultRepo sourceSha repositoryFullName owner_id ownerId source context query error status ok message""".split())
safe.update(["",":","/"," ","=","-","_",",","."])
class Redact(ast.NodeTransformer):
    def visit_Constant(self,n):
        if isinstance(n.value,bytes) or isinstance(n.value,str) and n.value not in safe:
            return ast.copy_location(ast.Constant("<redacted>"),n)
        return n
for name in ("github_connection.py","station.py","github_conversation_actions_v264.py"):
    p=ROOT/name
    if not p.exists():continue
    b=p.read_bytes()
    assert len(b)<5_000_000
    print("REPO_SOURCE",name,hashlib.sha256(b).hexdigest())
    t=ast.parse(b)
    for n in t.body:
        if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        if name=="github_connection.py" and (re.search(r"repo|command|connection|context|agent_events|read_inference|access",n.name,re.I)):
            print("REPO_FN",name,n.name,[a.arg for a in n.args.args])
            if n.name in {"_repo_name","_current_connection","_implicit_repo_command","is_github_command","choose_repository","repositories","_read_context_from_result","_effective_access","_github_command","agent_events","read_inference","command_events","is_github_conversation","_load"}:
                print(ast.unparse(Redact().visit(n))[:22000])
        elif name!="github_connection.py":
            calls=sorted({a.attr for a in ast.walk(n) if isinstance(a,ast.Attribute) and isinstance(a.value,ast.Name) and a.value.id=="github_connection"})
            if calls:print("REPO_CALLER",name,n.name,calls)
            if name=="station.py" and n.name in {"send","_run"}:
                # Emit just statements enclosing GitHub routing calls, not
                # unrelated source or configuration values.
                for node in ast.walk(n):
                    if isinstance(node,(ast.If,ast.Assign,ast.AnnAssign,ast.Expr,ast.Return)) and any(isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=="github_connection" for x in ast.walk(node)):
                        if isinstance(node,ast.If) and len(list(ast.walk(node)))>400: continue
                        print("STATION_ROUTING",ast.unparse(Redact().visit(node))[:12000])
print("SWRLZ_GITHUB_REPO_ROUTING_INSPECTED")
