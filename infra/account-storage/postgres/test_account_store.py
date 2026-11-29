"""Integration tests for disposable PostgreSQL only."""
import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor

import psycopg
from cryptography.exceptions import InvalidTag

from account_store import AccountStore, VersionConflict


class AccountStoreTests(unittest.TestCase):
    def setUp(self):
        self.dsn = os.environ["SWRLZ_TEST_POSTGRES_DSN"]
        self.key = secrets.token_bytes(32)
        self.store = AccountStore(self.dsn, {"test": self.key}, "test")
        self.subject = "synthetic-" + secrets.token_hex(12)
        self.a = self.store.resolve_verified_subject(self.subject)
        self.b = self.store.resolve_verified_subject(self.subject + "-other")

    def test_identity_and_session(self):
        self.assertEqual(self.store.resolve_verified_subject(self.subject), self.a)
        self.assertNotEqual(self.a, self.b)
        token = self.store.issue_session(self.a)
        self.assertEqual(self.store.session_owner(token), self.a)
        self.assertIsNone(self.store.session_owner("invalid"))
        self.assertTrue(self.store.revoke_session(token))
        self.assertIsNone(self.store.session_owner(token))
        self.assertFalse(self.store.revoke_session(token))
        token = self.store.issue_session(self.b)
        with psycopg.connect(self.dsn) as conn:
            conn.execute("""UPDATE swrlz_account.login_session
                            SET created_at=clock_timestamp()-interval '2 days',
                                expires_at=clock_timestamp()-interval '1 day'
                            WHERE owner_id=%s""", (self.b,))
        self.assertIsNone(self.store.session_owner(token))

    def test_encryption_owner_and_cas(self):
        secret = {"body": "synthetic-private-payload"}
        self.assertEqual(self.store.put(self.a, "chat_thread", "t", secret, expected_version=0), 1)
        self.assertEqual(self.store.get(self.a, "chat_thread", "t"), (1, secret))
        self.assertIsNone(self.store.get(self.b, "chat_thread", "t"))
        with psycopg.connect(self.dsn) as conn:
            conn.execute("SELECT set_config('swrlz.owner_id', %s, true)", (str(self.a),))
            raw = bytes(conn.execute("""SELECT ciphertext FROM swrlz_account.record
                                        WHERE owner_id=%s AND collection='chat_thread' AND record_id='t'""",
                                     (self.a,)).fetchone()[0])
        self.assertNotIn(b"synthetic-private-payload", raw)
        wrong = AccountStore(self.dsn, {"test": secrets.token_bytes(32)}, "test")
        with self.assertRaises(InvalidTag):
            wrong.get(self.a, "chat_thread", "t")
        with self.assertRaises(VersionConflict):
            self.store.put(self.a, "chat_thread", "t", {}, expected_version=0)
        def update(n):
            try:
                self.store.put(self.a, "chat_thread", "t", {"n": n}, expected_version=1)
                return True
            except VersionConflict:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(update, range(4))), 1)
        self.assertEqual(self.store.get(self.a, "chat_thread", "t")[0], 2)
        self.assertFalse(self.store.delete(self.a, "chat_thread", "t", expected_version=1))
        self.assertFalse(self.store.delete(self.b, "chat_thread", "t", expected_version=2))
        self.assertTrue(self.store.delete(self.a, "chat_thread", "t", expected_version=2))
        self.assertIsNone(self.store.get(self.a, "chat_thread", "t"))

    def test_restart_and_key_rotation(self):
        self.store.put(self.a, "engine_project", "p", {"model": [1,2,3]}, expected_version=0)
        rotated = AccountStore(self.dsn, {"test": self.key, "new": secrets.token_bytes(32)}, "new")
        self.assertEqual(rotated.get(self.a, "engine_project", "p"), (1, {"model": [1,2,3]}))
        self.assertEqual(rotated.put(self.a, "engine_project", "p", {"model": [4]}, expected_version=1), 2)
        with self.assertRaises(KeyError):
            self.store.get(self.a, "engine_project", "p")
        self.assertEqual(rotated.get(self.a, "engine_project", "p"), (2, {"model": [4]}))


if __name__ == "__main__":
    unittest.main()
