"""Owner-scoped encrypted storage for the existing GitHub OAuth contract.
Only trusted server routes may supply a verified Google owner. No GitHub API calls.
"""
from __future__ import annotations
import hashlib
import json
import re
import secrets
from datetime import timedelta
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException

OWNER=re.compile(r"google:[A-Za-z0-9_-]{1,255}")
STATE=re.compile(r"[A-Za-z0-9_-]{43}")
CONNECTION_KEY=hashlib.sha256(b"swrlz-github-connection-v1").digest()

class GitHubOAuthStore:
    def __init__(self,store):
        self.store=store

    def _owner(self,conn,owner):
        if not isinstance(owner,str) or not OWNER.fullmatch(owner):
            raise HTTPException(401,"ACCOUNT_OWNER_INVALID")
        row=conn.execute("""SELECT owner_id FROM swrlz_account.identity
            WHERE provider='google' AND provider_subject=%s""",(owner[7:],)).fetchone()
        if row is None:
            raise HTTPException(401,"ACCOUNT_OWNER_INVALID")
        self.store._scope(conn,row[0])
        return row[0]

    @staticmethod
    def _aad(owner,kind,key,kid):
        return json.dumps(["swrlz-github-oauth-v1",str(owner),kind,key.hex(),kid],separators=(",",":")).encode("ascii")

    def _encrypt(self,owner,kind,key,item):
        raw=json.dumps(item,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
        if len(raw)>32000:
            raise ValueError("OAuth payload too large")
        kid=self.store._active_key
        nonce=secrets.token_bytes(12)
        return kid,nonce+AESGCM(self.store._keys[kid]).encrypt(nonce,raw,self._aad(owner,kind,key,kid))

    def _decrypt(self,owner,kind,key,row):
        if row is None: return None
        kid,cipher=row
        cipher=bytes(cipher)
        item=json.loads(AESGCM(self.store._keys[kid]).decrypt(cipher[:12],cipher[12:],self._aad(owner,kind,key,kid)))
        if not isinstance(item,dict):
            raise ValueError("Invalid OAuth payload")
        return item

    def _state_key(self,state):
        if not isinstance(state,str) or not STATE.fullmatch(state):
            raise HTTPException(403,"GITHUB_OAUTH_STATE_INVALID")
        return hashlib.sha256(state.encode("ascii")).digest()

    def configured(self):
        try:
            with self.store._connection() as conn:
                row=conn.execute("""SELECT NOT rolsuper AND NOT rolbypassrls,
                  (SELECT relrowsecurity AND relforcerowsecurity FROM pg_class
                   WHERE oid=to_regclass('swrlz_account.github_oauth'))
                  FROM pg_roles WHERE rolname=current_user""").fetchone()
                conn.execute("SELECT 1 FROM swrlz_account.github_oauth LIMIT 0")
                return bool(row and all(row))
        except Exception:
            return False

    def load_connection(self,owner):
        with self.store._connection() as conn:
            oid=self._owner(conn,owner)
            row=conn.execute("""SELECT key_id,ciphertext FROM swrlz_account.github_oauth
                WHERE owner_id=%s AND kind='connection' AND record_key=%s""",(oid,CONNECTION_KEY)).fetchone()
            item=self._decrypt(oid,"connection",CONNECTION_KEY,row)
            if item is not None and (item.get("owner")!=owner or not item.get("token")):
                raise ValueError("Invalid connection identity")
            return item

    def save_connection(self,owner,item):
        if not isinstance(item,dict) or item.get("owner")!=owner or not isinstance(item.get("token"),str) or not item["token"]:
            raise ValueError("Invalid connection")
        with self.store._connection() as conn:
            oid=self._owner(conn,owner)
            kid,cipher=self._encrypt(oid,"connection",CONNECTION_KEY,item)
            conn.execute("""INSERT INTO swrlz_account.github_oauth(owner_id,kind,record_key,key_id,ciphertext)
                VALUES (%s,'connection',%s,%s,%s)
                ON CONFLICT(owner_id,kind,record_key) DO UPDATE
                SET key_id=EXCLUDED.key_id,ciphertext=EXCLUDED.ciphertext""",(oid,CONNECTION_KEY,kid,cipher))

    def disconnect(self,owner):
        with self.store._connection() as conn:
            oid=self._owner(conn,owner)
            # Revoke local authorization and any outstanding state for this owner.
            conn.execute("DELETE FROM swrlz_account.github_oauth WHERE owner_id=%s",(oid,))

    def save_state(self,owner,state,item):
        key=self._state_key(state)
        if not isinstance(item,dict) or item.get("owner")!=owner:
            raise ValueError("Invalid state owner")
        with self.store._connection() as conn:
            oid=self._owner(conn,owner)
            conn.execute("""DELETE FROM swrlz_account.github_oauth WHERE owner_id=%s
                AND kind='state' AND expires_at<=clock_timestamp()""",(oid,))
            kid,cipher=self._encrypt(oid,"state",key,item)
            return conn.execute("""INSERT INTO swrlz_account.github_oauth
                (owner_id,kind,record_key,key_id,ciphertext,expires_at)
                VALUES (%s,'state',%s,%s,%s,clock_timestamp()+%s)
                ON CONFLICT DO NOTHING""",(oid,key,kid,cipher,timedelta(seconds=600))).rowcount==1

    def consume_state(self,owner,state):
        key=self._state_key(state)
        with self.store._connection() as conn:
            oid=self._owner(conn,owner)
            row=conn.execute("""DELETE FROM swrlz_account.github_oauth
                WHERE owner_id=%s AND kind='state' AND record_key=%s
                  AND expires_at>clock_timestamp() RETURNING key_id,ciphertext""",(oid,key)).fetchone()
        # Commit consumption before decrypting or invoking the remote token exchange.
        item=self._decrypt(oid,"state",key,row)
        if item is not None and item.get("owner")!=owner:
            raise ValueError("Invalid state identity")
        return item
