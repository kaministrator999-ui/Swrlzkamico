"""Candidate capability policy for owner-approved QA and persistent Codex.

Not a login provider. The caller must establish first-party owner consent
before issue/revoke. No ordinary account endpoints may accept these tokens.
Storage must provide atomic owner-scoped CAS and verify owner existence.
"""
from __future__ import annotations
import hashlib
import hmac
import re
import secrets
import time
import uuid

ACCESS_TTL = 3600
QA_TTL = 3600
IDLE_TTL = 90 * 86400
CAP = 32
READ = frozenset({"project.read"})
WRITE = frozenset({"project.read", "project.write"})
QA = frozenset({"qa.view"})
TOKEN = re.compile(r"(swa2|swr2)_([0-9a-f]{32})_([0-9a-f]{32})_([A-Za-z0-9_-]{43})")
PROJECT_ID = re.compile(r"[0-9a-f]{32}")
# Browser-facing QA routes must be purpose-built projections. Never accept
# a general Google session, pass-through path, or arbitrary method.
QA_ROUTES = frozenset({
    ("GET", "/api/forge/qa/profile"),
    ("GET", "/api/forge/qa/projects"),
    ("GET", "/api/forge/qa/project"),
    ("GET", "/api/forge/qa/session"),
})
CODEX_ROUTES = {
    ("GET", "/api/forge/agent/session"): "project.read",
    ("GET", "/api/forge/agent/project"): "project.read",
    ("PUT", "/api/forge/agent/project"): "project.write",
}

class Denied(Exception):
    """Invalid, expired, revoked or insufficient grant; never include a secret."""

class Conflict(Exception):
    """Storage CAS failed. Callers must not treat this as a successful write."""

def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()

def match_token(token, prefix):
    if not isinstance(token, str):
        raise Denied("Invalid credential")
    m = TOKEN.fullmatch(token)
    if not m or m[1] != prefix:
        raise Denied("Invalid credential")
    return m[2], m[3]

def mint(prefix, owner, grant_id):
    return f"{prefix}_{owner}_{grant_id}_{secrets.token_urlsafe(32)}"

def owner_hex(owner):
    return uuid.UUID(str(owner)).hex

class Grants:
    """store.read(owner) -> (version, records); store.cas(owner, version, records).
    store.exists(owner) must check current identity, including deletion status.
    The store must return independent copies and raise Conflict on stale CAS.
    Only the server constructs this class and invokes owner-consent methods.
    """
    def __init__(self, store, clock=time.time):
        self.store = store
        self.clock = clock

    def _read(self, owner):
        if not self.store.exists(owner):
            raise Denied("Owner unavailable")
        return self.store.read(owner)

    def _change(self, owner, mutate):
        for _ in range(6):
            version, rows = self._read(owner)
            result = mutate(rows)
            try:
                self.store.cas(owner, version, rows)
                return result
            except Conflict:
                continue
        raise Conflict("Grant update not confirmed")

    def issue(self, owner, *, kind, projects, scopes, persistent=False):
        """Trusted call AFTER explicit verified owner approval, not an API route."""
        owner = owner_hex(owner)
        if type(persistent) is not bool or kind not in ("codex", "chromium"):
            raise Denied("Invalid connection")
        if not isinstance(scopes, (list, tuple, set, frozenset)):
            raise Denied("Invalid scope")
        if not all(isinstance(scope, str) for scope in scopes):
            raise Denied("Invalid scope")
        allowed = frozenset(scopes)
        if not isinstance(projects, (list, tuple)) or len(projects) > 32 or (kind == "codex" and not projects):
            raise Denied("Select owned projects")
        if not all(isinstance(p, str) and PROJECT_ID.fullmatch(p) for p in projects):
            raise Denied("Invalid project")
        if len(set(projects)) != len(projects):
            raise Denied("Duplicate project")
        if kind == "chromium":
            if persistent or allowed != QA:
                raise Denied("Chromium is temporary and view-only")
        elif allowed not in (READ, WRITE):
            raise Denied("Invalid Codex scope")
        # Project ownership must also be revalidated by the trusted issuance
        # caller and each project handler; a project ID is not authorization.
        grant_id = secrets.token_hex(16)
        access = mint("swa2", owner, grant_id)
        refresh = mint("swr2", owner, grant_id) if persistent else None
        t = self.clock()
        record = {"id":grant_id,"kind":kind,"projects":list(projects),
                  "scopes":sorted(allowed),"persistent":persistent,
                  "accessDigest":digest(access),
                  "accessUntil":t+(QA_TTL if kind=="chromium" else ACCESS_TTL),
                  "refreshDigest":digest(refresh) if refresh else None,
                  "idleUntil":t+IDLE_TTL if refresh else None}
        def insert(rows):
            # Remove expired temporary or inactive durable grants. Do not
            # discard a durable grant merely because its access token expired.
            for key, row in list(rows.items()):
                limit = row["idleUntil"] if row["persistent"] else row["accessUntil"]
                if limit <= t:
                    del rows[key]
            if len(rows) >= CAP:
                raise Denied("Connection capacity")
            rows[grant_id] = record
        self._change(owner, insert)
        return self._reply(record, access, refresh)

    @staticmethod
    def _reply(row, access, refresh):
        return {"grantId":row["id"],"accessToken":access,"refreshToken":refresh,
                "accessUntil":row["accessUntil"],"persistent":row["persistent"],
                "scopes":list(row["scopes"]),"projects":list(row["projects"])}

    def rotate(self, refresh):
        owner, key = match_token(refresh, "swr2")
        t = self.clock()
        def change(rows):
            row = rows.get(key)
            if (not row or not row["persistent"] or row["kind"] != "codex"
                or row["idleUntil"] <= t
                or not hmac.compare_digest(row["refreshDigest"], digest(refresh))):
                raise Denied("Refresh denied")
            access = mint("swa2", owner, key)
            replacement = mint("swr2", owner, key)
            row.update(accessDigest=digest(access), accessUntil=t+ACCESS_TTL,
                       refreshDigest=digest(replacement), idleUntil=t+IDLE_TTL)
            return self._reply(row, access, replacement)
        return self._change(owner, change)

    def authorize(self, access, *, method, path, project=None):
        owner, key = match_token(access, "swa2")
        _, rows = self._read(owner)
        row = rows.get(key)
        if (not row or row["accessUntil"] <= self.clock()
            or not hmac.compare_digest(row["accessDigest"], digest(access))):
            raise Denied("Access denied")
        route = (method, path)
        if row["kind"] == "chromium":
            if route not in QA_ROUTES or row["scopes"] != ["qa.view"]:
                raise Denied("Read-only QA route denied")
        elif CODEX_ROUTES.get(route) not in row["scopes"]:
            raise Denied("Codex route denied")
        if path.endswith("/project") and project is None:
            raise Denied("Project required")
        if project is not None and project not in row["projects"]:
            raise Denied("Project outside consent")
        return {"owner":owner,"grantId":key,"kind":row["kind"],
                "projects":tuple(row["projects"]),"scopes":tuple(row["scopes"]),
                "persistent":row["persistent"],"accessUntil":row["accessUntil"]}

    def list(self, owner):
        """Trusted first-party owner management, never a capability endpoint."""
        _, rows = self._read(owner_hex(owner))
        t = self.clock()
        return [{k:row[k] for k in ("id","kind","projects","scopes","persistent",
                                   "accessUntil","idleUntil")}
                for row in rows.values()
                if (row["idleUntil"] if row["persistent"] else row["accessUntil"]) > t]

    def revoke(self, owner, grant_id):
        """Trusted first-party owner management; CAS makes revocation durable."""
        owner = owner_hex(owner)
        if not isinstance(grant_id, str) or not PROJECT_ID.fullmatch(grant_id):
            raise Denied("Invalid grant")
        def change(rows):
            if grant_id not in rows:
                raise Denied("Connection not found")
            del rows[grant_id]
        self._change(owner, change)
