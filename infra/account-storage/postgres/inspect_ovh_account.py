#!/usr/bin/env python3
"""Read-only bounded runtime contract inspection. No code imports, secrets or user data."""
import ast
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

ROOT = Path("/srv/swrlz/staging/chat-ovh-preview")
UNIT = "swrlz-chat-preview.service"
MODULES = ("ovh_chat", "station", "account_chat_store", "account_profile_store",
           "forge_embed", "forge_project_store", "chatgpt_account_memory")
ACCOUNT = re.compile(r"account|google|forge|profile|project|session|redis|upstash|storage|pair|embed", re.I)
ENV_KEY = re.compile(r"^[A-Z][A-Z0-9_]{2,100}$")
ROUTE = re.compile(r"^/(?:api/(?:account|forge)(?:/[^\s]{0,180})?|forge/login)$")

def literal(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""

def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return dotted(node.value) + "." + node.attr
    return ""

def signature(node):
    args = node.args
    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return {"name": node.name, "parameters": names, "line": node.lineno}

def inspect(p):
    data = p.read_bytes()
    if len(data) > 4 * 1024 * 1024:
        raise ValueError("Module exceeds inspection bound")
    tree = ast.parse(data)
    imports, keys, routes, functions, classes, old_origins = set(), set(), [], [], [], set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports.update(a.name for a in n.names if ACCOUNT.search(a.name))
        elif isinstance(n, ast.ImportFrom):
            if n.module and ACCOUNT.search(n.module):
                imports.add(n.module)
        elif isinstance(n, ast.Call):
            if n.args and dotted(n.func) in ("os.getenv", "getenv", "os.environ.get", "environ.get"):
                key = literal(n.args[0])
                if ENV_KEY.fullmatch(key) and ACCOUNT.search(key):
                    keys.add(key)
        elif isinstance(n, ast.Subscript) and dotted(n.value) in ("os.environ", "environ"):
            key = literal(n.slice)
            if ENV_KEY.fullmatch(key) and ACCOUNT.search(key):
                keys.add(key)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            if ENV_KEY.fullmatch(n.value) and ACCOUNT.search(n.value) and "_" in n.value:
                keys.add(n.value)
            if n.value in ("https://kamiloki-swyrlz.hf.space",
                           "https://kamiloki-swrlz-forge-moba.static.hf.space",
                           "https://kamiloki-swrlz-forge-moba.hf.space",
                           "https://swrlz-engine.duckdns.org",
                           "https://swrlz-chat.duckdns.org:8443"):
                old_origins.add(n.value)
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            route_found = False
            for d in n.decorator_list:
                if isinstance(d, ast.Call) and d.args:
                    method = dotted(d.func).rsplit(".", 1)[-1]
                    path = literal(d.args[0])
                    if method in ("get", "post", "put", "patch", "delete", "api_route") and ROUTE.fullmatch(path):
                        routes.append({"method": method, "path": path, **signature(n)})
                        route_found = True
            if route_found or ACCOUNT.search(n.name) or p.stem.startswith(("account_", "forge_")):
                functions.append(signature(n))
        elif isinstance(n, ast.ClassDef) and (ACCOUNT.search(n.name) or p.stem.startswith(("account_", "forge_"))):
            classes.append({"name": n.name, "methods": [signature(m) for m in n.body
                           if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]})
    return {"file": p.name, "sha256": hashlib.sha256(data).hexdigest(),
            "imports": sorted(imports), "environment_names": sorted(keys),
            "known_origin_literals": sorted(old_origins),
            "routes": routes, "functions": functions, "classes": classes}

def main():
    # Only fixed, top-level application source files; never inspect runtime data directories.
    print("=== SWRLZ ACCOUNT CONTRACT ===")
    for name in MODULES:
        p = ROOT / (name + ".py")
        if p.is_file() and p.resolve().is_relative_to(ROOT.resolve()):
            try:
                result = inspect(p)
            except (OSError, SyntaxError, ValueError):
                print(name, "INSPECTION_FAILED")
                continue
            print(json.dumps(result, separators=(",", ":")))
        else:
            print(name, "NOT_FOUND")
    result = subprocess.run(["systemctl", "show", UNIT, "-p", "User", "-p", "Group",
                             "-p", "ActiveState"], capture_output=True, text=True, check=True)
    print(result.stdout.strip())
    print("postgres_driver", bool(importlib.util.find_spec("psycopg")))
    print("crypto_driver", bool(importlib.util.find_spec("cryptography")))
    print("SWRLZ_ACCOUNT_CONTRACT_INSPECTION_COMPLETE")

if __name__ == "__main__":
    main()
