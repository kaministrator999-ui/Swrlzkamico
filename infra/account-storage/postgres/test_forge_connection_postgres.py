"""Real PostgreSQL integration tests against a disposable database only."""
import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
import psycopg
from cryptography.exceptions import InvalidTag
from account_store import AccountStore
from forge_connection_policy import Grants, Denied, ACCESS_TTL
from forge_connection_store import PostgresGrantCAS, COLLECTION, RECORD

P = "a" * 32
PATH = "/api/forge/agent/project"

class PostgresConnectionTests(unittest.TestCase):
    def setUp(self):
        self.dsn = os.environ["SWRLZ_TEST_POSTGRES_DSN"]
        self.key = secrets.token_bytes(32)
        self.store = AccountStore(self.dsn, {"test":self.key}, "test")
        with self.store._connection() as conn:
            row = conn.execute("SELECT NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()
            self.assertTrue(row[0], "Must use restricted disposable role")
        self.a = self.store.resolve_verified_subject("agent-fixture-"+secrets.token_hex(12))
        self.b = self.store.resolve_verified_subject("agent-fixture-"+secrets.token_hex(12))
        self.t = 1000
        self.g = Grants(PostgresGrantCAS(self.store), lambda:self.t)

    def issue(self):
        return self.g.issue(self.a,kind="codex",projects=[P],scopes=["project.read"],persistent=True)

    def test_encrypted_restart_and_revoke(self):
        a = self.issue()
        with self.store._connection() as conn:
            self.store._scope(conn,self.a)
            raw = bytes(conn.execute("SELECT ciphertext FROM swrlz_account.record WHERE owner_id=%s AND collection=%s AND record_id=%s",(self.a,COLLECTION,RECORD)).fetchone()[0])
            self.store._scope(conn,self.b)
            self.assertEqual(conn.execute("SELECT count(*) FROM swrlz_account.record WHERE owner_id=%s AND collection=%s",(self.a,COLLECTION)).fetchone()[0],0)
        for token in (a["accessToken"],a["refreshToken"]):
            self.assertNotIn(token.encode(),raw)
        _, rows = self.store.get(self.a,COLLECTION,RECORD)
        self.assertNotIn(a["refreshToken"],repr(rows))
        self.assertNotIn(a["accessToken"],repr(rows))
        wrong = AccountStore(self.dsn,{"test":secrets.token_bytes(32)},"test")
        with self.assertRaises(InvalidTag):
            wrong.get(self.a,COLLECTION,RECORD)
        self.assertIsNone(self.store.get(self.b,COLLECTION,RECORD))
        self.t += ACCESS_TTL
        fresh = AccountStore(self.dsn,{"test":self.key},"test")
        self.g = Grants(PostgresGrantCAS(fresh),lambda:self.t)
        b = self.g.rotate(a["refreshToken"])
        self.g.authorize(b["accessToken"],method="GET",path=PATH,project=P)
        with self.assertRaises(Denied):
            self.g.revoke(self.b,b["grantId"])
        self.g.revoke(self.a,b["grantId"])
        self.g = Grants(PostgresGrantCAS(fresh),lambda:self.t)
        with self.assertRaises(Denied):
            self.g.rotate(b["refreshToken"])
        with self.assertRaises(Denied):
            self.g.authorize(b["accessToken"],method="GET",path=PATH,project=P)

    def test_station_registration_preserves_route_boundaries(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from station_account_adapter import StationStore
        from forge_connection_runtime import install_station
        app = FastAPI()
        @app.get("/existing-health")
        def health():
            return {"ok": True}
        kwargs = dict(station_store=StationStore(self.store),
                      legacy_authenticate=lambda request: (None, None),
                      load_login=lambda sid: None)
        install_station(app, **kwargs)
        client = TestClient(app)
        self.assertEqual(client.get("/existing-health").json(), {"ok": True})
        for path in ("/forge/agent", "/forge/connections", "/forge/qa"):
            self.assertEqual(client.get(path).status_code, 200)
        for path in ("/api/forge/agent/grants", "/api/forge/connections/grants",
                     "/api/forge/qa/profile"):
            self.assertIn(client.get(path).status_code, (401, 403))
        with self.assertRaisesRegex(RuntimeError, "already registered"):
            install_station(app, **kwargs)

    def test_verified_subject_mapping_matches_station(self):
        from station_account_adapter import StationStore
        subject = "mapping-fixture-" + secrets.token_hex(12)
        expected = self.store.resolve_verified_subject(subject)
        adapter = PostgresGrantCAS(self.store)
        station = StationStore(self.store)
        self.assertEqual(adapter.resolve_owner("google:" + subject), expected.hex)
        self.assertEqual(adapter.google_owner(expected.hex), "google:" + subject)
        self.assertEqual(station._lookup("google:" + subject), expected)
        self.assertTrue(adapter.exists(expected.hex))
        with self.assertRaises(Denied):
            adapter.resolve_owner("google:missing-" + secrets.token_hex(12))
        with self.assertRaises(Denied):
            adapter.resolve_owner(subject)

    def test_real_concurrent_rotation(self):
        a = self.issue()
        def attempt(_):
            g = Grants(PostgresGrantCAS(AccountStore(self.dsn,{"test":self.key},"test")),lambda:self.t)
            try:return g.rotate(a["refreshToken"])
            except Denied:return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(attempt,range(4)))
        self.assertEqual(sum(x is not None for x in replies),1)
        b = next(x for x in replies if x is not None)
        self.g.authorize(b["accessToken"],method="GET",path=PATH,project=P)
        with self.assertRaises(Denied):
            self.g.authorize(a["accessToken"],method="GET",path=PATH,project=P)

    def test_qa_has_no_renewal_or_write(self):
        a = self.g.issue(self.a,kind="chromium",projects=[P],scopes=["qa.view"])
        self.assertIsNone(a["refreshToken"])
        self.g.authorize(a["accessToken"],method="GET",path="/api/forge/qa/project",project=P)
        for method,path in (("PUT",PATH),("POST","/api/forge/qa/project"),("GET","/api/account/me")):
            with self.assertRaises(Denied):
                self.g.authorize(a["accessToken"],method=method,path=path,project=P)
        self.g.revoke(self.a,a["grantId"])
        with self.assertRaises(Denied):
            self.g.authorize(a["accessToken"],method="GET",path="/api/forge/qa/project",project=P)

if __name__=="__main__":unittest.main()
