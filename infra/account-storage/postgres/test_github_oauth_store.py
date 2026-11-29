import os,secrets,unittest
from concurrent.futures import ThreadPoolExecutor
import psycopg
from account_store import AccountStore
from github_oauth_store import GitHubOAuthStore

class GitHubOAuthTests(unittest.TestCase):
    def setUp(self):
        self.dsn=os.environ["SWRLZ_TEST_POSTGRES_DSN"]
        self.key=secrets.token_bytes(32)
        self.core=AccountStore(self.dsn,{"test":self.key},"test")
        self.store=GitHubOAuthStore(self.core)
        self.a="google:"+secrets.token_hex(12)
        self.b="google:"+secrets.token_hex(12)
        self.oid=self.core.resolve_verified_subject(self.a[7:])
        self.core.resolve_verified_subject(self.b[7:])
        self.assertTrue(self.store.configured())
    def test_connection_isolation_and_restart(self):
        data={"owner":self.a,"token":"synthetic-secret-token","login":"synthetic","repo":"example/repo"}
        self.store.save_connection(self.a,data)
        self.assertIsNone(self.store.load_connection(self.b))
        restarted=GitHubOAuthStore(AccountStore(self.dsn,{"test":self.key},"test"))
        self.assertEqual(restarted.load_connection(self.a),data)
        with psycopg.connect(self.dsn) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM swrlz_account.github_oauth").fetchone()[0],0)
            self.core._scope(c,self.oid)
            cipher=c.execute("SELECT ciphertext FROM swrlz_account.github_oauth").fetchone()[0]
            self.assertNotIn(b"synthetic-secret-token",bytes(cipher))
        wrong=GitHubOAuthStore(AccountStore(self.dsn,{"test":secrets.token_bytes(32)},"test"))
        with self.assertRaises(Exception): wrong.load_connection(self.a)
        restarted.disconnect(self.a)
        self.assertIsNone(self.store.load_connection(self.a))
    def test_state_single_use_and_owner_binding(self):
        state=secrets.token_urlsafe(32)
        payload={"owner":self.a,"verifier":secrets.token_urlsafe(48),"access":"read"}
        self.assertTrue(self.store.save_state(self.a,state,payload))
        self.assertFalse(self.store.save_state(self.a,state,payload))
        self.assertIsNone(self.store.consume_state(self.b,state))
        with ThreadPoolExecutor(max_workers=6) as pool:
            results=list(pool.map(lambda _:self.store.consume_state(self.a,state),range(6)))
        self.assertEqual(results.count(payload),1)
        self.assertEqual(results.count(None),5)
    def test_state_expiry_and_disconnect(self):
        state=secrets.token_urlsafe(32)
        self.store.save_state(self.a,state,{"owner":self.a})
        with psycopg.connect(self.dsn) as c:
            self.core._scope(c,self.oid)
            c.execute("UPDATE swrlz_account.github_oauth SET expires_at=clock_timestamp()-interval '1 second' WHERE kind='state'")
        self.assertIsNone(self.store.consume_state(self.a,state))
        state2=secrets.token_urlsafe(32)
        self.store.save_state(self.a,state2,{"owner":self.a})
        self.store.disconnect(self.a)
        self.assertIsNone(self.store.consume_state(self.a,state2))
