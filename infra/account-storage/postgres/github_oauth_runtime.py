"""HTTP-facing bridge for PostgreSQL GitHub OAuth; no credential export."""
import json
import os
from pathlib import Path
from fastapi import HTTPException
from github_oauth_store import GitHubOAuthStore
from station_account_adapter import _runtime as station_runtime

CALLBACK="https://swrlz-chat.duckdns.org:8443/api/github/callback"
def oauth_settings(legacy):
    # Preserve legacy fields for callers that still require the old Redis
    # helpers; only the OAuth connection itself no longer depends on them.
    c=dict(legacy)
    directory=os.environ.get("CREDENTIALS_DIRECTORY","")
    if directory:
        secret_file=Path(directory)/"swrlz-github-oauth-secret"
        if secret_file.is_file():
            c["secret"]=secret_file.read_text().strip()
    c["callback"]=c.get("callback") or CALLBACK
    return c

def store():
    return GitHubOAuthStore(station_runtime().store)

def oauth_config(c):
    if not all(c.get(k) for k in ("client","secret","callback")):
        raise HTTPException(503,"GITHUB_OAUTH_CONFIG_MISSING")
    if c["callback"]!=CALLBACK:
        raise HTTPException(503,"GITHUB_OAUTH_CALLBACK_INVALID")
    if not store().configured():
        raise HTTPException(503,"GITHUB_POSTGRES_STORAGE_UNAVAILABLE")
    return c

def _call(method,*args):
    try:
        return getattr(store(),method)(*args)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503,"GITHUB_POSTGRES_STORAGE_UNAVAILABLE") from None

def load(owner): return _call("load_connection",owner)
def save(owner,item): return _call("save_connection",owner,item)
def save_state(owner,state,item):
    return "OK" if _call("save_state",owner,state,item) else None
def consume_state_json(owner,state):
    item=_call("consume_state",owner,state)
    return json.dumps(item,separators=(",",":")) if item is not None else None
def disconnect(owner): return _call("disconnect",owner)
