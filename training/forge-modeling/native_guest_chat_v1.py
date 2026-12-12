"""Encrypted, expiring guest chat snapshots, separate from Google account records.

Only Station's existing server-issued session cookie can retrieve its own record.
Persist completed thread snapshots, never active generation/worker state.
"""
import ast
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time
from contextlib import contextmanager

TTL=86400
MAX_RAW=32_000_000
MAX_STORE=256_000_000
TOKEN=re.compile(r"[0-9a-f]{32}\Z")
RECORD=re.compile(r"[0-9a-f]{64}\.bin\Z")
FIELDS=("revision","currentId","threads","ownerGoogleId")

class GuestStore:
    def __init__(self,root,key,owner,clock=time.time):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        if len(key)!=32 or not isinstance(owner,str) or owner.startswith("google:"):
            raise ValueError("GUEST_STORE_CONFIG")
        self.root=Path(root);self.owner=owner;self.clock=clock
        self.lookup_key=hmac.digest(key,b"swrlz-guest-lookup-v1","sha256")
        self.aead=AESGCM(hmac.digest(key,b"swrlz-guest-encryption-v1","sha256"))
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True)
        st=self.root.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:
            raise ValueError("GUEST_STORE_DIRECTORY")
    @contextmanager
    def locked(self):
        fd=os.open(self.root/".lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            st=os.fstat(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:
                raise ValueError("GUEST_STORE_LOCK")
            fcntl.flock(fd,fcntl.LOCK_EX)
            yield
        finally:os.close(fd)
    def identity(self,key):
        if not isinstance(key,str) or not TOKEN.fullmatch(key):return None
        digest=hmac.digest(self.lookup_key,key.encode("ascii"),"sha256")
        return self.root/(digest.hex()+".bin"),b"swrlz-guest-chat-v1:"+digest
    def clean(self):
        now=self.clock();total=0
        for entry in self.root.iterdir():
            if not RECORD.fullmatch(entry.name) and not entry.name.startswith(".guest-tmp-"):continue
            st=entry.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:
                raise ValueError("GUEST_STORE_RECORD")
            if st.st_mtime+TTL<=now:entry.unlink()
            else:total+=st.st_size
        return total
    def validate(self,data):
        if (not isinstance(data,dict) or set(data)!=set(FIELDS)
            or data["ownerGoogleId"]!=self.owner or type(data["revision"]) is not int
            or data["revision"]<0 or not isinstance(data["currentId"],str)
            or not isinstance(data["threads"],list)):raise ValueError("GUEST_SNAPSHOT_INVALID")
        return data
    def read_locked(self,identity):
        path,aad=identity
        try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        except FileNotFoundError:return None
        with os.fdopen(fd,"rb") as f:
            st=os.fstat(f.fileno())
            if (not stat.S_ISREG(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077
                or st.st_size>MAX_RAW+4096):raise ValueError("GUEST_STORE_RECORD")
            raw=f.read(MAX_RAW+4096)
        item=json.loads(self.aead.decrypt(raw[:12],raw[12:],aad))
        if item["expires"]<=self.clock():path.unlink(missing_ok=True);return None
        return {**self.validate(item["snapshot"]),"activeGeneration":None}
    def load(self,key):
        identity=self.identity(key)
        if identity is None:return None
        with self.locked():
            self.clean()
            return self.read_locked(identity)
    def save(self,key,state,expected):
        identity=self.identity(key)
        if identity is None or type(expected) is not int or expected<0:raise ValueError("GUEST_SESSION_INVALID")
        data=self.validate({k:state[k] for k in FIELDS})
        if data["revision"]!=expected+1:raise ValueError("GUEST_REVISION_INVALID")
        raw=json.dumps({"expires":self.clock()+TTL,"snapshot":data},ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
        if len(raw)>MAX_RAW:raise ValueError("GUEST_SNAPSHOT_TOO_LARGE")
        path,aad=identity
        with self.locked():
            total=self.clean()
            prior=self.read_locked(identity)
            if prior is not None and prior["revision"]!=expected:return False
            nonce=os.urandom(12);cipher=nonce+self.aead.encrypt(nonce,raw,aad)
            old=path.stat().st_size if path.exists() else 0
            if total-old+len(cipher)>MAX_STORE:raise ValueError("GUEST_STORE_FULL")
            fd,tmp=tempfile.mkstemp(prefix=".guest-tmp-",dir=self.root)
            try:
                with os.fdopen(fd,"wb") as f:f.write(cipher);f.flush();os.fsync(f.fileno())
                os.replace(tmp,path)
                dirfd=os.open(self.root,os.O_DIRECTORY|os.O_RDONLY)
                try:os.fsync(dirfd)
                finally:os.close(dirfd)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        return True

def runtime(owner):
    import pwd
    home=Path(pwd.getpwuid(os.geteuid()).pw_dir)
    if not home.is_absolute() or str(home) in ("/","/nonexistent") or not home.is_dir():
        raise ValueError("GUEST_STATE_HOME")
    root=home/".local/state/swrlz-guest-chat-v1"
    for source in (Path("/srv/swrlz/source"),Path("/srv/swrlz/staging")):
        if root.resolve().is_relative_to(source):raise ValueError("GUEST_STATE_NOT_DURABLE")
    key=bytes.fromhex((Path(os.environ["CREDENTIALS_DIRECTORY"])/"swrlz-account-key").read_text().strip())
    return GuestStore(root,key,owner)

def _unavailable():
    from fastapi import HTTPException
    return HTTPException(503,"GUEST_CHAT_STORAGE_UNAVAILABLE")

def load_snapshot(key,owner):
    if not isinstance(key,str) or not TOKEN.fullmatch(key):return None
    try:return runtime(owner).load(key)
    except Exception:raise _unavailable() from None

def _session_key(state,sessions,owner):
    if state.get("ownerGoogleId")!=owner:raise ValueError("GUEST_OWNER_INVALID")
    keys=[k for k,v in sessions.items() if v is state and isinstance(k,str) and TOKEN.fullmatch(k)]
    if len(keys)!=1:raise ValueError("GUEST_SESSION_INVALID")
    return keys[0]

def save_snapshot(state,expected,sessions,owner):
    try:return runtime(owner).save(_session_key(state,sessions,owner),state,expected)
    except Exception:raise _unavailable() from None

def restore_snapshot(state,sessions,owner):
    try:
        fresh=runtime(owner).load(_session_key(state,sessions,owner))
        if fresh is not None:state.update(fresh)
        return fresh
    except Exception:raise _unavailable() from None

def patch_station(source):
    marker="# SWRLZ_GUEST_CHAT_DURABILITY_V1"
    if marker in source:return source
    tree=ast.parse(source)
    def fn(name):
        found=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name]
        if len(found)!=1:raise ValueError("GUEST_STATION_FUNCTION_DRIFT")
        return found[0]
    session=fn("_session")
    initial=[n for n in ast.walk(session) if isinstance(n,ast.Assign) and
             any(ast.unparse(t)=="_sessions[key]" for t in n.targets) and isinstance(n.value,ast.Dict)]
    if len(initial)!=1:raise ValueError("GUEST_INITIAL_STATE_DRIFT")
    data=ast.literal_eval(initial[0].value);owner=data.get("ownerGoogleId")
    if (not isinstance(owner,str) or owner.startswith("google:") or data.get("revision")!=0
        or data.get("threads")!=[] or data.get("activeGeneration") is not None
        or data.get("currentId")!=""):raise ValueError("GUEST_OWNER_DRIFT")
    guards=[n for n in ast.walk(session) if isinstance(n,ast.If) and initial[0] in n.body and "key not in _sessions" in ast.unparse(n.test)]
    if len(guards)!=1:raise ValueError("GUEST_COOKIE_GUARD_DRIFT")
    n=guards[0];ind=" "*n.col_offset
    insert=[(n.lineno-1,n.lineno-1,[ind+marker+"\n",
          ind+"from native_guest_chat_v1 import load_snapshot as _load_guest_snapshot\n",
          ind+"if key and key not in _sessions:\n",
          ind+"    restored = _load_guest_snapshot(key,"+repr(owner)+")\n",
          ind+"    if restored is not None:_sessions[key] = restored\n"])]
    persist=fn("_persist_chat_snapshot")
    guards=[n for n in ast.walk(persist) if isinstance(n,ast.If) and ast.unparse(n.test)=="not owner.startswith('google:')" and len(n.body)==1 and isinstance(n.body[0],ast.Return) and ast.unparse(n.body[0])=="return True"]
    if len(guards)!=1:raise ValueError("GUEST_SAVE_GUARD_DRIFT")
    # Replace the whole guard, not the return's physical line: the installed
    # Station uses an inline suite, while older sources use a multiline suite.
    n=guards[0];ind=" "*n.col_offset
    insert.append((n.lineno-1,n.end_lineno,[
        ind+"if not owner.startswith('google:'):\n",
        ind+"    from native_guest_chat_v1 import save_snapshot as _save_guest_snapshot\n",
        ind+"    return _save_guest_snapshot(s,expected_revision,_sessions,"+repr(owner)+")\n"]))
    restore=fn("_restore_chat_from_store")
    n=restore.body[-1]
    if ast.unparse(n)!="return None":raise ValueError("GUEST_RESTORE_DRIFT")
    ind=" "*n.col_offset
    insert.append((n.lineno-1,n.lineno-1,[ind+"if s.get('ownerGoogleId')=="+repr(owner)+":\n",ind+"    from native_guest_chat_v1 import restore_snapshot as _restore_guest_snapshot\n",ind+"    return _restore_guest_snapshot(s,_sessions,"+repr(owner)+")\n"]))
    lines=source.splitlines(keepends=True)
    for lo,hi,rows in sorted(insert,reverse=True):lines[lo:hi]=rows
    result="".join(lines);compile(result,"station.py","exec");return result

def check_patch():
    source="""def _session(request):
    _, user = _account_session(request)
    owner = str((user or {}).get('id') or 'guest')
    if owner.startswith('google:'):
        key = 'account-test'
        with _lock:
            if key not in _sessions:
                stored = account_chat_store.load_chat(owner)
                _sessions[key] = stored or {'revision':0,'currentId':'','threads':[],'activeGeneration':None,'ownerGoogleId':owner}
            return key,_sessions[key]
    key=request.cookies.get('station')
    with _lock:
        if not key or key not in _sessions or _sessions[key].get('ownerGoogleId')!='guest':
            key=uuid.uuid4().hex
            _sessions[key]={'revision':0,'currentId':'','threads':[],'activeGeneration':None,'ownerGoogleId':'guest'}
        return key,_sessions[key]

def _persist_chat_snapshot(s,expected_revision):
    owner=str(s.get('ownerGoogleId') or '')
    if not owner.startswith('google:'):return True
    return account_chat_store.save_chat(owner,s,expected_revision)

def _restore_chat_from_store(s):
    owner=str(s.get('ownerGoogleId') or '')
    if owner.startswith('google:'):
        fresh=account_chat_store.load_chat(owner)
        if fresh:s.update(fresh)
        return fresh
    return None
"""
    for fixture in (source,source.replace("if not owner.startswith('google:'):return True","if not owner.startswith('google:'):\n        return True")):
        result=patch_station(fixture)
        assert patch_station(result)==result
        tree=ast.parse(result)
        funcs={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
        save=funcs["_persist_chat_snapshot"]
        guard=next(n for n in save.body if isinstance(n,ast.If))
        assert len(guard.body)==2 and isinstance(guard.body[0],ast.ImportFrom)
        assert ast.unparse(guard.body[1])=="return _save_guest_snapshot(s, expected_revision, _sessions, 'guest')"
        assert ast.unparse(save.body[-1])=="return account_chat_store.save_chat(owner, s, expected_revision)"
        assert "_load_guest_snapshot" in ast.unparse(funcs["_session"])
        assert "_restore_guest_snapshot" in ast.unparse(funcs["_restore_chat_from_store"])
        compile(result,"station.py","exec")
    print("SWRLZ_GUEST_CHAT_PATCH_FIXTURES_OK",flush=True)

def selftest():
    check_patch()
    with tempfile.TemporaryDirectory() as root:
        key=b"k"*32;owner="guest";token="a"*32
        store=GuestStore(root,key,owner)
        state={"revision":1,"currentId":"test","threads":[{"id":"test","messages":[{"role":"assistant","text":"synthetic native checkpoint"}]}],"ownerGoogleId":owner,"activeGeneration":{"terminal":False}}
        assert store.save(token,state,0)
        recovered=GuestStore(root,key,owner).load(token)
        assert recovered["threads"]==state["threads"] and recovered["activeGeneration"] is None
        assert store.load("b"*32) is None and store.load("../escape") is None
        assert store.save(token,{**state,"revision":2},1)
        assert not store.save(token,state,0)
        path,_=store.identity(token)
        assert b"synthetic native checkpoint" not in path.read_bytes()
        assert GuestStore(root,key,owner,clock=lambda:time.time()+TTL+1).load(token) is None
    print("SWRLZ_GUEST_CHAT_DURABILITY_FIXTURES_OK",flush=True)
if __name__=="__main__":selftest()
