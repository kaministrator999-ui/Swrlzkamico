#!/usr/bin/env python3
"""Correct obsolete hosting instructions without representing GitHub as connected."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import urllib.request

ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
UI=ROOT/"chat/§wyrlz/index.html"
EXPECTED="fe823c0709dd040b161d9e274a25bdb3f9ab961b92894de57817698ccc982867"
OLD="Hugging Face is missing these names: "
OLD_END=". Add each in Space Settings → Variables and secrets, then refresh."
NEW="GitHub connection is not configured on OVH. Missing configuration: "
NEW_END=". Your Google account is signed in. GitHub is a separate optional connection."

def patch_text(s):
    assert s.count(OLD)==1 and s.count(OLD_END)==1, "Unexpected live notice shape"
    out=s.replace(OLD,NEW,1).replace(OLD_END,NEW_END,1)
    assert OLD not in out and OLD_END not in out
    return out

def atomic(data,mode):
    fd,name=tempfile.mkstemp(prefix=".account-ui-",dir=UI.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name,UI)
    finally:
        if os.path.exists(name): os.unlink(name)

def verify_js(s):
    node=subprocess.check_output(["/srv/swrlz/browser-venv/bin/python","-I","-c","from playwright._impl._driver import compute_driver_executable; print(compute_driver_executable()[0])"],text=True,timeout=10).strip()
    assert Path(node).is_file() and os.access(node,os.X_OK)
    blocks=re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>",s,re.I)
    assert blocks
    for block in blocks:
        if not block.strip(): continue
        with tempfile.NamedTemporaryFile(suffix=".js",mode="w",encoding="utf-8") as f:
            f.write(block);f.flush()
            subprocess.run([node,"--check",f.name],check=True,timeout=20)

def main():
    assert os.geteuid()!=0 and UI.is_file() and not UI.is_symlink()
    assert UI.resolve().is_relative_to(ROOT.resolve())
    original=UI.read_bytes()
    print("NOTICE_UI_INPUT_SHA256",hashlib.sha256(original).hexdigest(),flush=True)
    # Exactly two unique literal substitutions, no other source changes.
    candidate=patch_text(original.decode())
    verify_js(candidate)
    mode=stat.S_IMODE(UI.stat().st_mode)
    backup=UI.with_name(UI.name+".pre-ovh-connected-tools-notice")
    if not backup.exists():
        with backup.open("xb") as f: f.write(original)
    try:
        atomic(candidate.encode(),mode)
        with urllib.request.urlopen("http://127.0.0.1:8766/",timeout=15) as r:
            served=r.read(5_000_000).decode()
        assert NEW in served and NEW_END in served and OLD not in served
    except BaseException:
        atomic(original,mode)
        print("SWRLZ_CONNECTED_TOOLS_NOTICE_ROLLBACK",flush=True)
        raise
    print("SWRLZ_CONNECTED_TOOLS_NOTICE_LIVE_OK",flush=True)
    print("GitHub integration not yet configured; no credential or account storage changes.",flush=True)

if __name__=="__main__":
    main()
