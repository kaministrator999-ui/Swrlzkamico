"""Read-only OVH account integration discovery; never prints credentials."""
import ast,json,urllib.request,urllib.error
from pathlib import Path
root=Path("/srv/swrlz/staging/chat-ovh-preview")
tree=ast.parse((root/"station.py").read_text())
for n in tree.body:
    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ("_account_session","_legacy_account_session","account_google","account_status"):
        keys=sorted({x.value for x in ast.walk(n) if isinstance(x,ast.Constant) and isinstance(x.value,str) and x.value in ("sub","id","email","providerSubject","googleClientId","identity","user","google_sub","googleSubject")})
        names=sorted({x.id for x in ast.walk(n) if isinstance(x,ast.Name) and ("google" in x.id.lower() or "account" in x.id.lower())})
        print("ACCOUNT_CONTRACT",n.name,keys,names)
for path in ("/api/account/status","/api/drive-cache/manifest"):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8766"+path,timeout=10) as r:
            print("INTERNAL_ROUTE",path,r.status)
    except urllib.error.HTTPError as e:
        print("INTERNAL_ROUTE",path,e.code)
print("SWRLZ_DRIVE_CACHE_INTERNAL_PROBE_OK",flush=True)
