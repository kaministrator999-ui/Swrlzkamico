#!/usr/bin/env python3
"""Local isolated repository; no SSH, sudo, production files or services."""
import importlib.util
import os
import subprocess
import tempfile
from pathlib import Path
p=Path(__file__).with_name("ovh_revision_gate.py")
spec=importlib.util.spec_from_file_location("gate",p)
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
with tempfile.TemporaryDirectory() as d:
    g.SOURCE=Path(d)
    def git(*a):return subprocess.check_output(["git","-C",d,*a],text=True).strip()
    git("init","-q","-b","main")
    git("config","user.name","fixture")
    git("config","user.email","fixture@example.invalid")
    f=Path(d)/"data";f.write_text("chat")
    git("add","data");git("commit","-qm","chat")
    target=git("rev-parse","HEAD")
    f.write_text("engine");git("commit","-qam","engine")
    tip=git("rev-parse","HEAD");git("update-ref","refs/remotes/origin/main",tip)
    observed=[]
    def legacy(cmd,capture=False):
        if cmd=="swrlz-source-sync":return "SWRLZ_SOURCE_SYNC_OK\n"+tip+"\n"
        observed.append((cmd,git("rev-parse","HEAD"),f.read_text()))
    g.legacy=legacy
    g.transaction("chat",target)
    assert observed==[("swrlz-chat-deploy",target,"chat")]
    assert git("rev-parse","HEAD")==tip and git("branch","--show-current")=="main" and f.read_text()=="engine"
    for action,sha in [("shell",target),("chat",";touch /tmp/no"),("chat","0"*40)]:
        try:g.transaction(action,sha)
        except (RuntimeError,subprocess.CalledProcessError):pass
        else:raise AssertionError("Invalid operation accepted")
    assert git("rev-parse","HEAD")==tip
    def fail(cmd,capture=False):
        if capture:return "SWRLZ_SOURCE_SYNC_OK\n"+tip+"\n"
        raise RuntimeError("synthetic deployment failure")
    g.legacy=fail
    try:g.transaction("chat",target)
    except RuntimeError:pass
    else:raise AssertionError("Failure swallowed")
    assert git("rev-parse","HEAD")==tip and f.read_text()=="engine"
    # New same-component source invalidates an old release, but unrelated data did not.
    chat=Path(d)/"chat";chat.mkdir();(chat/"config").write_text("new chat source")
    git("add","chat");git("commit","-qm","new chat source")
    newer=git("rev-parse","HEAD");git("update-ref","refs/remotes/origin/main",newer)
    def sync_new(cmd,capture=False):
        if capture:return "SWRLZ_SOURCE_SYNC_OK\n"+newer+"\n"
        raise AssertionError("Stale deployment reached action")
    g.legacy=sync_new
    try:g.transaction("chat",target)
    except subprocess.CalledProcessError:pass
    else:raise AssertionError("Stale component input accepted")
    assert git("rev-parse","HEAD")==newer
    f.write_text("local edits")
    try:g.transaction("chat",target)
    except RuntimeError:pass
    else:raise AssertionError("Dirty source accepted")
    assert f.read_text()=="local edits"
# Real separate-process advisory locking: contender cannot acquire until owner exits.
import fcntl,sys
with tempfile.TemporaryDirectory() as d:
    lock=Path(d)/"checkout.lock";lock.touch()
    with lock.open("r+") as owner:
        fcntl.flock(owner,fcntl.LOCK_EX)
        code="import fcntl,sys; f=open(sys.argv[1],'r+'); fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)"
        blocked=subprocess.run([sys.executable,"-I","-c",code,str(lock)],capture_output=True)
        assert blocked.returncode!=0 and b"BlockingIOError" in blocked.stderr
    assert subprocess.run([sys.executable,"-I","-c",code,str(lock)],capture_output=True).returncode==0
print("SWRLZ_REVISION_GATE_FIXTURES_OK")
