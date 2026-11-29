#!/usr/bin/env python3
"""Read-only connected-tools contract and TLS diagnostics. Never read credentials."""
import ast
import hashlib
import json
import re
import subprocess
import urllib.request
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
UI=ROOT/"chat/§wyrlz/index.html"
HOSTS=(("swrlz-chat.duckdns.org",8443),("swrlz-engine.duckdns.org",443))

def read(p):
    assert p.is_file() and p.resolve().is_relative_to(ROOT.resolve()) and p.stat().st_size<5_000_000
    return p.read_bytes()

def inspect_python(name):
    p=ROOT/name
    if not p.exists():
        print("NOT_FOUND",name);return
    data=read(p); tree=ast.parse(data)
    print("SOURCE",name,hashlib.sha256(data).hexdigest())
    for fn in tree.body:
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        routes=[]
        for d in fn.decorator_list:
            if isinstance(d,ast.Call) and d.args and isinstance(d.args[0],ast.Constant):
                val=d.args[0].value
                if isinstance(val,str) and re.fullmatch(r"/(?:api/)?(?:github|forge)(?:/[a-zA-Z0-9_{}./-]+)?",val):
                    routes.append(val)
        if routes or name=="github_connection.py":
            keys=sorted({n.value for n in ast.walk(fn) if isinstance(n,ast.Constant) and isinstance(n.value,str)
                         and re.fullmatch(r"(?:SWRLZ_GITHUB|UPSTASH_REDIS)_[A-Z_]+",n.value)})
            calls=sorted({n.func.attr for n in ast.walk(fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and
                          isinstance(n.func.value,ast.Name) and n.func.value.id in ("gh","github_connection","account_chat_store")})
            print("CONTRACT",json.dumps({"function":fn.name,"args":[a.arg for a in fn.args.args],"routes":routes,"config_names":keys,"calls":calls}))
def main():
    data=read(UI);s=data.decode()
    print("UI_SHA256",hashlib.sha256(data).hexdigest())
    for needle in ("Hugging Face is missing these names:","Space Settings","GitHub · connected tools","UPSTASH_REDIS_REST_URL"):
        print("UI_TEXT",json.dumps({"needle":needle,"count":s.count(needle)}))
    # Only matching string literals, not arbitrary JS code or runtime values.
    for m in re.finditer(r"""(?:["'`])([^"'\x60\n]{0,350}(?:Hugging Face is missing|Space Settings)[^"'\x60\n]{0,350})(?:["'\x60])""",s):
        v=m.group(1)
        if len(v)<500 and not re.search(r"(?i)token=[^\s]+|secret=[^\s]+|gh[pousr]_",v):
            print("UI_MESSAGE",json.dumps(v))
    for name in ("station.py","github_connection.py"):
        inspect_python(name)
    for host,port in HOSTS:
        url=f"https://{host}:{port}/"
        result=subprocess.run(["curl","--noproxy","*","-sS","--max-time","15","-o","/dev/null","-w","%{http_code} %{ssl_verify_result}",url],capture_output=True,text=True,timeout=20)
        print("HTTPS_PROBE",host,port,result.returncode,result.stdout.strip())
        # Retrieve public leaf metadata; do not print full certificates.
        tls=subprocess.run(["openssl","s_client","-connect",f"{host}:{port}","-servername",host,"-verify_hostname",host,"-verify_return_error"],input="",capture_output=True,text=True,timeout=20)
        cert=subprocess.run(["openssl","x509","-noout","-issuer","-subject","-dates","-ext","subjectAltName"],input=tls.stdout,capture_output=True,text=True,timeout=10)
        print("TLS_CERT",host,port,"verified",tls.returncode==0,cert.stdout.strip())
    with urllib.request.urlopen("http://127.0.0.1:8766/api/account/status",timeout=10) as response:
        obj=json.load(response)
    print("ACCOUNT_STATUS",json.dumps({"durable":obj.get("durable"),"authority":obj.get("authority")}))
    print("SWRLZ_CONNECTED_TOOLS_INSPECTION_OK")
if __name__=="__main__":
    main()
