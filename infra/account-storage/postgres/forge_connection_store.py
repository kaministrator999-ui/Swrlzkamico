"""Durable grant storage using existing encrypted AccountStore and owner RLS.

Candidate only. Requires 004_agent_grants.sql, reviewed migration and isolated
integration tests before activation. No production endpoint installed here.
"""
from __future__ import annotations
import uuid
from account_store import VersionConflict
from forge_connection_policy import Conflict, Denied

COLLECTION = "agent_grant"
RECORD = "forge-connections:v2"

class PostgresGrantCAS:
    def __init__(self, account_store):
        self.store = account_store

    def exists(self, owner):
        with self.store._connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM swrlz_account.identity WHERE owner_id=%s AND provider='google'",
                (uuid.UUID(owner),)).fetchone()
        return row is not None

    def read(self, owner):
        row = self.store.get(uuid.UUID(owner), COLLECTION, RECORD)
        if row is None:
            return 0, {}
        version, records = row
        if not isinstance(records, dict):
            raise Denied("Invalid connection store")
        return version, records

    def cas(self, owner, version, records):
        try:
            self.store.put(uuid.UUID(owner), COLLECTION, RECORD, records,
                           expected_version=version)
        except VersionConflict as exc:
            raise Conflict("Connection record changed") from exc
