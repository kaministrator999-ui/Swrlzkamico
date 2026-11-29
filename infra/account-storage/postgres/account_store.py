"""Fresh PostgreSQL account-store primitives; not yet connected to OVH routes.

Only trusted server code may call these methods. Identity resolution MUST follow
Google signature, audience, issuer and expiry verification. Never pass browser
claims directly to resolve_verified_subject. No network listener is provided.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import timedelta
from typing import Any

import psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class VersionConflict(Exception):
    """The supplied version is stale, or the record already exists."""


class AccountStore:
    def __init__(self, dsn: str, keys: dict[str, bytes], active_key: str):
        if not dsn or active_key not in keys or not keys:
            raise ValueError("Missing account storage configuration")
        if any(len(key) != 32 for key in keys.values()):
            raise ValueError("Account encryption requires 32-byte AES keys")
        self._dsn = dsn
        self._keys = dict(keys)
        self._active_key = active_key

    def _connection(self):
        return psycopg.connect(self._dsn, connect_timeout=5)

    @staticmethod
    def _scope(conn, owner_id: uuid.UUID):
        conn.execute("SELECT set_config('swrlz.owner_id', %s, true)", (str(uuid.UUID(str(owner_id))),))

    @staticmethod
    def _aad(owner_id, collection, record_id, version, key_id):
        return json.dumps(
            ["swrlz-record-v1", str(uuid.UUID(str(owner_id))), collection, record_id, version, key_id],
            ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")

    def resolve_verified_subject(self, subject: str) -> uuid.UUID:
        if not isinstance(subject, str) or not 1 <= len(subject) <= 255:
            raise ValueError("Invalid verified subject")
        with self._connection() as conn:
            row = conn.execute(
                """INSERT INTO swrlz_account.identity(owner_id,provider,provider_subject)
                   VALUES (%s,'google',%s)
                   ON CONFLICT(provider,provider_subject)
                   DO UPDATE SET provider_subject=EXCLUDED.provider_subject
                   RETURNING owner_id""",
                (uuid.uuid4(), subject),
            ).fetchone()
            return row[0]

    @staticmethod
    def _digest(token: str) -> bytes:
        if not isinstance(token, str) or len(token) != 43:
            raise ValueError("Invalid session token")
        return hashlib.sha256(token.encode("ascii")).digest()

    def issue_session(self, owner_id: uuid.UUID, *, ttl_seconds: int = 604800) -> str:
        if not 1 <= ttl_seconds <= 604800:
            raise ValueError("Invalid session TTL")
        token = secrets.token_urlsafe(32)
        with self._connection() as conn:
            conn.execute(
                """INSERT INTO swrlz_account.login_session(token_digest,owner_id,expires_at)
                   VALUES (%s,%s,clock_timestamp()+%s)""",
                (self._digest(token), owner_id, timedelta(seconds=ttl_seconds)),
            )
        return token

    def session_owner(self, token: str) -> uuid.UUID | None:
        try:
            digest = self._digest(token)
        except (ValueError, UnicodeError):
            return None
        with self._connection() as conn:
            row = conn.execute(
                """SELECT owner_id FROM swrlz_account.login_session
                   WHERE token_digest=%s AND revoked_at IS NULL AND expires_at>clock_timestamp()""",
                (digest,),
            ).fetchone()
            return row[0] if row else None

    def revoke_session(self, token: str) -> bool:
        try:
            digest = self._digest(token)
        except (ValueError, UnicodeError):
            return False
        with self._connection() as conn:
            return conn.execute(
                """UPDATE swrlz_account.login_session SET revoked_at=clock_timestamp()
                   WHERE token_digest=%s AND revoked_at IS NULL""",
                (digest,),
            ).rowcount == 1

    def put(self, owner_id, collection: str, record_id: str, payload: Any, *, expected_version: int) -> int:
        """Create with version 0, or update only the exact current version."""
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError("Invalid expected version")
        version = expected_version + 1
        key_id = self._active_key
        nonce = secrets.token_bytes(12)
        plaintext = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        ciphertext = nonce + AESGCM(self._keys[key_id]).encrypt(
            nonce, plaintext, self._aad(owner_id, collection, record_id, version, key_id)
        )
        with self._connection() as conn:
            self._scope(conn, owner_id)
            if expected_version == 0:
                result = conn.execute(
                    """INSERT INTO swrlz_account.record(owner_id,collection,record_id,version,key_id,ciphertext)
                       VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                    (owner_id, collection, record_id, version, key_id, ciphertext),
                )
            else:
                result = conn.execute(
                    """UPDATE swrlz_account.record
                       SET version=%s,key_id=%s,ciphertext=%s,updated_at=clock_timestamp()
                       WHERE owner_id=%s AND collection=%s AND record_id=%s AND version=%s""",
                    (version, key_id, ciphertext, owner_id, collection, record_id, expected_version),
                )
            if result.rowcount != 1:
                raise VersionConflict("Record version conflict")
        return version

    def get(self, owner_id, collection: str, record_id: str):
        with self._connection() as conn:
            self._scope(conn, owner_id)
            row = conn.execute(
                """SELECT version,key_id,ciphertext FROM swrlz_account.record
                   WHERE owner_id=%s AND collection=%s AND record_id=%s""",
                (owner_id, collection, record_id),
            ).fetchone()
        if row is None:
            return None
        version, key_id, ciphertext = row
        raw = bytes(ciphertext)
        plaintext = AESGCM(self._keys[key_id]).decrypt(
            raw[:12], raw[12:], self._aad(owner_id, collection, record_id, version, key_id)
        )
        return version, json.loads(plaintext)

    def delete(self, owner_id, collection: str, record_id: str, *, expected_version: int) -> bool:
        with self._connection() as conn:
            self._scope(conn, owner_id)
            return conn.execute(
                """DELETE FROM swrlz_account.record
                   WHERE owner_id=%s AND collection=%s AND record_id=%s AND version=%s""",
                (owner_id, collection, record_id, expected_version),
            ).rowcount == 1
