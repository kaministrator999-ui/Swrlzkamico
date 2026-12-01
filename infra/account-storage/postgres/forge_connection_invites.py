"""Owner-created invitation policy, independent of account login.

An invitation is a one-time capability for an already approved app-specific
connection. It is not a Google credential, account session or general login.
This module is not a public endpoint; callers must verify the first-party
owner before create/list/cancel and revalidate project ownership on claim.
Outstanding invitations are intentionally lost on service restart.
"""
from __future__ import annotations
import hashlib
import re
import secrets
import threading
import time
from forge_connection_policy import Denied, PROJECT_ID, owner_hex, READ, WRITE, QA

TTL=300
CAP=128
PER_OWNER=8
INVITE=re.compile(r"swi2_[A-Za-z0-9_-]{43}")

def _digest(value):
    if not isinstance(value,str) or not INVITE.fullmatch(value):
        raise Denied("Invalid invitation")
    return hashlib.sha256(value.encode("ascii")).hexdigest()

class Invitations:
    def __init__(self,clock=time.time):
        self.clock=clock
        self._lock=threading.RLock()
        self._rows={}

    def _prune(self):
        for key,row in tuple(self._rows.items()):
            if row["expiresAt"]<=self.clock():
                del self._rows[key]

    def create(self,owner,*,kind,projects,scopes,persistent=False):
        owner=owner_hex(owner)
        if (kind not in ("chromium","codex") or type(persistent) is not bool
            or not isinstance(projects,(list,tuple)) or len(projects)>32
            or not all(isinstance(p,str) and PROJECT_ID.fullmatch(p) for p in projects)
            or len(set(projects))!=len(projects)
            or not isinstance(scopes,(list,tuple))
            or not all(isinstance(s,str) for s in scopes)
            or len(set(scopes))!=len(scopes)):
            raise Denied("Invalid invitation permissions")
        allowed=frozenset(scopes)
        if kind=="chromium":
            if persistent or allowed!=QA:
                raise Denied("Chromium invitation must be view only")
        elif not projects or allowed not in (READ,WRITE):
            raise Denied("Select authorized Codex projects and scopes")
        with self._lock:
            self._prune()
            if len(self._rows)>=CAP or sum(r["owner"]==owner for r in self._rows.values())>=PER_OWNER:
                raise Denied("Invitation capacity")
            code="swi2_"+secrets.token_urlsafe(32)
            row={"id":secrets.token_hex(16),"owner":owner,"kind":kind,
                 "projects":list(projects),"scopes":sorted(allowed),
                 "persistent":persistent,"expiresAt":self.clock()+TTL}
            self._rows[_digest(code)]=row
            return {"invitationId":row["id"],"invitationCode":code,"expiresAt":row["expiresAt"]}

    def consume(self,code,kind):
        """Consume once under lock. Claim cannot choose projects or scopes."""
        key=_digest(code)
        with self._lock:
            self._prune()
            row=self._rows.get(key)
            if not row or row["kind"]!=kind:
                raise Denied("Invalid or expired invitation")
            del self._rows[key]
            return {**row,"projects":list(row["projects"]),"scopes":list(row["scopes"])}

    def list(self,owner):
        owner=owner_hex(owner)
        with self._lock:
            self._prune()
            return [{k:(list(row[k]) if isinstance(row[k],list) else row[k])
                     for k in ("id","kind","projects","scopes","persistent","expiresAt")}
                    for row in self._rows.values() if row["owner"]==owner]

    def cancel(self,owner,invitation_id):
        owner=owner_hex(owner)
        if not isinstance(invitation_id,str) or not PROJECT_ID.fullmatch(invitation_id):
            raise Denied("Invalid invitation")
        with self._lock:
            self._prune()
            key=next((k for k,r in self._rows.items() if r["owner"]==owner and r["id"]==invitation_id),None)
            if key is None:raise Denied("Invitation not found")
            del self._rows[key]
