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
# Full cross-component contention test in an isolated temporary repository.
# Exercise the real transaction and advisory lock with only fake legacy actions.
import multiprocessing as mp
with tempfile.TemporaryDirectory() as d:
    root=Path(d);repo=root/"checkout";repo.mkdir()
    g.SOURCE=repo;g.LOCK=root/"checkout.lock";g.LOCK.touch()
    def git(*a):return subprocess.check_output(["git","-C",str(repo),*a],text=True).strip()
    git("init","-q","-b","main")
    git("config","user.name","fixture")
    git("config","user.email","fixture@example.invalid")
    chat=repo/"chat"/"config";chat.parent.mkdir()
    engine=repo/".deploy"/"engine-runtime"/"payload"/"manifest.json";engine.parent.mkdir(parents=True)
    chat.write_text("chat-old");engine.write_text("engine-old")
    git("add",".");git("commit","-qm","baseline")
    chat.write_text("chat-approved");git("commit","-qam","chat revision")
    chat_sha=git("rev-parse","HEAD")
    engine.write_text("engine-approved");git("commit","-qam","engine revision")
    engine_sha=git("rev-parse","HEAD")
    git("update-ref","refs/remotes/origin/main",engine_sha)
    ctx=mp.get_context("fork")
    chat_entered=ctx.Event();engine_attempting=ctx.Event();engine_entered=ctx.Event();release_chat=ctx.Event()
    def legacy(cmd,capture=False):
        if cmd=="swrlz-source-sync":return "SWRLZ_SOURCE_SYNC_OK\n"+engine_sha+"\n"
        if cmd=="swrlz-chat-deploy":
            assert git("rev-parse","HEAD")==chat_sha
            assert chat.read_text()=="chat-approved" and engine.read_text()=="engine-old"
            chat_entered.set()
            assert release_chat.wait(15),"Chat fixture release missing"
            assert git("rev-parse","HEAD")==chat_sha,"Engine changed chat checkout"
        elif cmd=="swrlz-engine-runtime-deploy":
            assert release_chat.is_set(),"Engine entered before chat release"
            assert git("rev-parse","HEAD")==engine_sha
            assert engine.read_text()=="engine-approved"
            engine_entered.set()
        else:raise AssertionError("Unexpected fixture action")
    g.legacy=legacy
    def worker(action,sha):
        if action=="engine-runtime":engine_attempting.set()
        os.environ["SSH_ORIGINAL_COMMAND"]="swrlz-pinned "+action+" "+sha
        g.main()
    first=ctx.Process(target=worker,args=("chat",chat_sha));second=ctx.Process(target=worker,args=("engine-runtime",engine_sha))
    processes=[]
    try:
        first.start();processes.append(first)
        assert chat_entered.wait(15),"Chat transaction did not enter"
        second.start();processes.append(second)
        assert engine_attempting.wait(15),"Engine contender did not start"
        assert not engine_entered.wait(.25),"Engine bypassed shared transaction lock"
        assert git("rev-parse","HEAD")==chat_sha
        release_chat.set()
        for proc in processes:
            proc.join(20)
            assert proc.exitcode==0,"Transaction worker failed"
        assert engine_entered.is_set(),"Engine transaction did not execute"
        assert git("rev-parse","HEAD")==engine_sha and git("branch","--show-current")=="main"
        assert chat.read_text()=="chat-approved" and engine.read_text()=="engine-approved"
        assert not git("status","--porcelain")
    finally:
        release_chat.set()
        for proc in processes:
            if proc.is_alive():proc.terminate()
            proc.join(5)
print("SWRLZ_CROSS_COMPONENT_CONTENTION_OK")
print("SWRLZ_REVISION_GATE_FIXTURES_OK")
