"""Narrow OVH Station integration of the tested account-only Forge transport.

The source hash is from live read-only inspection 46559151943. Preserve Google
verification, account cookies, PostgreSQL owner namespace and standalone routes.
No new account authority, no ingress changes, no native editor action dispatch.
"""
import ast
import hashlib

EXPECTED = "807d564471303f547756f4abeae2325e99b2dc5eb40f32f5658849793a10e357"
MARKER = "# OVH_FORGE_ACCOUNT_BRIDGE_V1"
HEADER = "x-swrlz-forge-session"

def patch_station(source, *, verify_hash=True):
    if verify_hash and hashlib.sha256(source.encode()).hexdigest() != EXPECTED:
        raise ValueError("Station source drift; inspect current authority before patching")
    if MARKER in source:
        raise ValueError("Already patched")
    tree = ast.parse(source)
    functions = {n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    legacy = functions["_account_session"]
    if legacy.decorator_list or [a.arg for a in legacy.args.args] != ["request"]:
        raise ValueError("Unexpected account resolver")
    expected = ast.parse("""def _account_session(request: Request):
    sid = request.cookies.get('swrlz_hf_account')
    if not sid:
        return (None, None)
    return (sid, account_chat_store.load_login(sid))
""").body[0]
    if ast.dump(legacy) != ast.dump(expected):
        raise ValueError("Unexpected account resolver body")
    logout = functions["account_logout"]
    calls = [n for n in ast.walk(logout) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="_account_session"]
    if len(calls)!=1:
        raise ValueError("Unexpected logout resolver")
    assignments = [n for n in logout.body if isinstance(n,ast.Assign) and n.value is calls[0]]
    if len(assignments)!=1:
        raise ValueError("Unexpected logout statement")
    # Existing same-origin logout guard stays before this branch.
    if not isinstance(logout.body[0],ast.If):
        raise ValueError("Expected existing logout origin guard")
    rows=source.splitlines(keepends=True)
    i=assignments[0].lineno-1
    rows.insert(i,'    if "x-swrlz-forge-session" in request.headers:\n        return _ovh_forge.logout(request)\n')
    a,b=legacy.lineno-1,legacy.end_lineno
    original="".join(rows[a:b])
    renamed=original.replace("def _account_session(", "def _legacy_account_session(",1)
    if renamed==original:
        raise ValueError("Resolver anchor drift")
    rows[a:b]=[renamed, """
# OVH_FORGE_ACCOUNT_BRIDGE_V1
import forge_embed_runtime as _ovh_forge

def _account_session(request: Request):
    sid, user = _ovh_forge.resolve_account(request)
    return (sid, user) if sid is not None else _legacy_account_session(request)

@app.get("/forge/login")
def _ovh_forge_login():
    return FileResponse(Path(__file__).with_name("forge_connect.html"), media_type="text/html",
        headers={"Cache-Control":"no-store","Content-Security-Policy":"frame-ancestors 'none'",
                 "Referrer-Policy":"no-referrer"})

@app.get("/forge/embed-client.js")
def _ovh_forge_client():
    return FileResponse(Path(__file__).with_name("forge_embed_client.js"), media_type="text/javascript",
        headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

_ovh_forge.install(app, _legacy_account_session, account_chat_store.load_login, account_only=True)
"""]
    out="".join(rows)
    ast.parse(out)
    return out
