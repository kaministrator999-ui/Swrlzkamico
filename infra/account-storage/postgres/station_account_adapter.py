"""Exact OVH station account_chat_store compatibility boundary.

Only server-side, already verified Google identity may be passed to save_login.
No token verification, cookie handling, or network endpoint is implemented here.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import secrets
import uuid
from pathlib import Path
from datetime import timedelta

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
from account_store import AccountStore, VersionConflict

LOGIN_TTL = 7 * 86400
CHAT_MAX_RAW = 32_000_000
SNAPSHOT_ID = "station-snapshot:v1"
SID = re.compile(r"[0-9a-f]{32}")
OWNER = re.compile(r"google:[A-Za-z0-9_-]{1,255}")
DSN = "host=/var/run/postgresql port=55432 dbname=swrlz_accounts user=swrlz_account_app"
KEY_ID = "record-v1"

def _subject(owner):
    if not isinstance(owner, str) or not OWNER.fullmatch(owner):
        raise HTTPException(401, "ACCOUNT_OWNER_INVALID")
    return owner[7:]

def _digest(sid):
    if not isinstance(sid, str) or not SID.fullmatch(sid):
        return None
    return hashlib.sha256(sid.encode("ascii")).digest()

def _unavailable(exc):
    return HTTPException(503, "ACCOUNT_STORAGE_UNAVAILABLE")

class StationStore:
    def __init__(self, store):
        self.store = store

    def configured(self):
        try:
            with self.store._connection() as conn:
                row = conn.execute("""SELECT current_user,
                    EXISTS (SELECT 1 FROM information_schema.columns
                        WHERE table_schema='swrlz_account' AND table_name='login_session'
                        AND column_name='user_ciphertext'),
                    NOT rolsuper AND NOT rolbypassrls
                    FROM pg_roles WHERE rolname=current_user""").fetchone()
                conn.execute("SELECT 1 FROM swrlz_account.record LIMIT 0")
                conn.execute("SELECT 1 FROM swrlz_account.identity LIMIT 0")
                return bool(row and row[1] and row[2])
        except Exception:
            return False

    def _lookup(self, owner):
        subject = _subject(owner)
        with self.store._connection() as conn:
            row = conn.execute("""SELECT owner_id FROM swrlz_account.identity
                WHERE provider='google' AND provider_subject=%s""", (subject,)).fetchone()
        if row is None:
            raise HTTPException(401, "ACCOUNT_OWNER_INVALID")
        return row[0]

    @staticmethod
    def _session_aad(owner_id, digest, key_id):
        return json.dumps(["swrlz-station-session-v1", str(owner_id), digest.hex(), key_id],
                          separators=(",", ":")).encode("ascii")

    def save_login(self, sid, user):
        digest = _digest(sid)
        if digest is None or not isinstance(user, dict):
            raise HTTPException(400, "ACCOUNT_LOGIN_INVALID")
        subject = _subject(user.get("id"))
        fields = {k: str(user.get(k) or "")[:512] for k in ("id","email","displayName","picture")}
        try:
            with self.store._connection() as conn:
                owner_id = conn.execute("""INSERT INTO swrlz_account.identity(owner_id,provider,provider_subject)
                    VALUES (%s,'google',%s) ON CONFLICT(provider,provider_subject)
                    DO UPDATE SET provider_subject=EXCLUDED.provider_subject RETURNING owner_id""",
                    (uuid.uuid4(),subject)).fetchone()[0]
                kid = self.store._active_key
                nonce = secrets.token_bytes(12)
                payload = json.dumps(fields,ensure_ascii=False,separators=(",",":")).encode("utf-8")
                cipher = nonce + AESGCM(self.store._keys[kid]).encrypt(
                    nonce,payload,self._session_aad(owner_id,digest,kid))
                conn.execute("""INSERT INTO swrlz_account.login_session
                    (token_digest,owner_id,expires_at,user_key_id,user_ciphertext)
                    VALUES (%s,%s,clock_timestamp()+%s,%s,%s)""",
                    (digest,owner_id,timedelta(seconds=LOGIN_TTL),kid,cipher))
        except Exception as exc:
            raise _unavailable(exc) from None

    def load_login(self, sid):
        digest = _digest(sid)
        if digest is None:
            return None
        try:
            with self.store._connection() as conn:
                row = conn.execute("""SELECT s.owner_id,i.provider_subject,s.user_key_id,s.user_ciphertext
                    FROM swrlz_account.login_session s
                    JOIN swrlz_account.identity i ON i.owner_id=s.owner_id
                    WHERE s.token_digest=%s AND s.revoked_at IS NULL
                    AND s.expires_at>clock_timestamp() AND i.provider='google'""",(digest,)).fetchone()
            if row is None or row[2] is None or row[3] is None:
                return None
            owner_id,subject,kid,cipher = row
            raw = bytes(cipher)
            user = json.loads(AESGCM(self.store._keys[kid]).decrypt(
                raw[:12],raw[12:],self._session_aad(owner_id,digest,kid)))
            if not isinstance(user,dict) or user.get("id") != "google:"+subject:
                raise ValueError("Identity mismatch")
            return user
        except Exception as exc:
            raise _unavailable(exc) from None

    def revoke_login(self, sid):
        digest = _digest(sid)
        if digest is None:
            return
        try:
            with self.store._connection() as conn:
                conn.execute("""UPDATE swrlz_account.login_session SET revoked_at=clock_timestamp()
                    WHERE token_digest=%s AND revoked_at IS NULL""",(digest,))
        except Exception as exc:
            raise _unavailable(exc) from None

    def load_chat(self, owner):
        try:
            owner_id = self._lookup(owner)
            record = self.store.get(owner_id,"chat_thread",SNAPSHOT_ID)
            if record is None:
                return None
            revision,data = record
            if (not isinstance(data,dict) or data.get("revision") != revision
                or data.get("ownerGoogleId") != owner or not isinstance(data.get("threads"),list)
                or not isinstance(data.get("currentId"),str)):
                raise ValueError("Invalid snapshot")
            return {"revision":revision,"currentId":data["currentId"],"threads":data["threads"],
                    "activeGeneration":None,"ownerGoogleId":owner}
        except HTTPException:
            raise
        except Exception as exc:
            raise _unavailable(exc) from None

    def save_chat(self, owner, state, expected_revision):
        _subject(owner)
        if (type(expected_revision) is not int or expected_revision < 0
            or not isinstance(state,dict) or type(state.get("revision")) is not int
            or state["revision"] != expected_revision+1 or state.get("ownerGoogleId") != owner):
            raise HTTPException(409,"ACCOUNT_CHAT_REVISION_INVALID")
        if not isinstance(state.get("currentId"),str) or not isinstance(state.get("threads"),list):
            raise HTTPException(400,"ACCOUNT_CHAT_SNAPSHOT_INVALID")
        data = {k:state[k] for k in ("revision","currentId","threads","ownerGoogleId")}
        try:
            raw = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
        except (ValueError,TypeError,UnicodeError):
            raise HTTPException(400,"ACCOUNT_CHAT_SNAPSHOT_INVALID") from None
        if len(raw)>CHAT_MAX_RAW:
            raise HTTPException(413,"ACCOUNT_CHAT_TOO_LARGE")
        try:
            owner_id = self._lookup(owner)
            self.store.put(owner_id,"chat_thread",SNAPSHOT_ID,data,expected_version=expected_revision)
            return True
        except VersionConflict:
            return False
        except HTTPException:
            raise
        except Exception as exc:
            raise _unavailable(exc) from None

def _runtime():
    try:
        directory = os.environ["CREDENTIALS_DIRECTORY"]
        key = bytes.fromhex((Path(directory)/"swrlz-account-key").read_text().strip())
        return StationStore(AccountStore(DSN,{KEY_ID:key},KEY_ID))
    except Exception as exc:
        raise _unavailable(exc) from None

def configured():
    try:
        return _runtime().configured()
    except HTTPException:
        return False

def save_login(sid,user): return _runtime().save_login(sid,user)
def load_login(sid):
    if _digest(sid) is None: return None
    return _runtime().load_login(sid)
def revoke_login(sid):
    if _digest(sid) is None: return None
    return _runtime().revoke_login(sid)
def load_chat(owner): return _runtime().load_chat(owner)
def save_chat(owner,state,expected_revision): return _runtime().save_chat(owner,state,expected_revision)
