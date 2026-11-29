"""Synthetic disposable DB integration tests; never use the live database."""
import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor

import psycopg
from fastapi import HTTPException
from account_store import AccountStore
from station_account_adapter import StationStore, SNAPSHOT_ID

class StationCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.dsn = os.environ["SWRLZ_TEST_POSTGRES_DSN"]
        self.key = secrets.token_bytes(32)
        self.store = StationStore(AccountStore(self.dsn,{"test":self.key},"test"))
        self.a = {"id":"google:synthetic_"+secrets.token_hex(12),"email":"a@example.invalid","displayName":"Synthetic A","picture":""}
        self.b = {"id":"google:synthetic_"+secrets.token_hex(12),"email":"b@example.invalid","displayName":"Synthetic B","picture":""}
        self.sid_a = secrets.token_hex(16)
        self.sid_b = secrets.token_hex(16)
        self.assertTrue(self.store.configured())
        self.store.save_login(self.sid_a,self.a)
        self.store.save_login(self.sid_b,self.b)

    def snapshot(self,owner,rev,text):
        return {"revision":rev,"currentId":"thread1","threads":[{"id":"thread1","text":text}],
                "activeGeneration":{"transient":True},"ownerGoogleId":owner}

    def test_session_restart_and_logout(self):
        self.assertEqual(self.store.load_login(self.sid_a),self.a)
        new=StationStore(AccountStore(self.dsn,{"test":self.key},"test"))
        self.assertEqual(new.load_login(self.sid_a),self.a)
        self.assertEqual(new.load_login(self.sid_b),self.b)
        self.assertIsNone(new.load_login("bad"))
        self.assertIsNone(new.load_login(secrets.token_hex(16)))
        with self.assertRaises(HTTPException):
            new.save_login(self.sid_a,self.b)
        self.assertEqual(new.load_login(self.sid_a),self.a)
        new.revoke_login(self.sid_a)
        self.assertIsNone(self.store.load_login(self.sid_a))
        self.assertEqual(self.store.load_login(self.sid_b),self.b)
        with psycopg.connect(self.dsn) as conn:
            conn.execute("""UPDATE swrlz_account.login_session
                SET created_at=clock_timestamp()-interval '2 days',
                    expires_at=clock_timestamp()-interval '1 day'
                WHERE owner_id=%s""",(self.store._lookup(self.b["id"]),))
        self.assertIsNone(self.store.load_login(self.sid_b))

    def test_snapshot_contract_and_revision(self):
        a,b=self.a["id"],self.b["id"]
        self.assertIsNone(self.store.load_chat(a))
        state=self.snapshot(a,1,"synthetic-private")
        self.assertTrue(self.store.save_chat(a,state,0))
        expected=dict(state,activeGeneration=None)
        self.assertEqual(self.store.load_chat(a),expected)
        self.assertIsNone(self.store.load_chat(b))
        self.assertFalse(self.store.save_chat(a,state,0))
        with self.assertRaises(HTTPException) as ex:
            self.store.save_chat(b,state,0)
        self.assertEqual(ex.exception.status_code,409)
        def attempt(i):
            return self.store.save_chat(a,self.snapshot(a,2,str(i)),1)
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(attempt,range(4))),1)
        self.assertEqual(self.store.load_chat(a)["revision"],2)
        self.assertTrue(self.store.save_chat(b,self.snapshot(b,1,"independent"),0))
        self.assertEqual(self.store.load_chat(b)["threads"][0]["text"],"independent")
        wrong=StationStore(AccountStore(self.dsn,{"test":secrets.token_bytes(32)},"test"))
        with self.assertRaises(HTTPException) as ex:
            wrong.load_chat(a)
        self.assertEqual(ex.exception.status_code,503)

    def test_ciphertext_and_no_raw_session_token(self):
        import hashlib
        with psycopg.connect(self.dsn) as conn:
            row=conn.execute("""SELECT token_digest,user_ciphertext FROM swrlz_account.login_session
                WHERE token_digest=%s""",(hashlib.sha256(self.sid_a.encode()).digest(),)).fetchone()
        self.assertIsNotNone(row)
        self.assertNotIn(self.sid_a.encode(),bytes(row[0]))
        self.assertNotIn(b"a@example.invalid",bytes(row[1]))
        wrong=StationStore(AccountStore(self.dsn,{"test":secrets.token_bytes(32)},"test"))
        with self.assertRaises(HTTPException) as ex:
            wrong.load_login(self.sid_a)
        self.assertEqual(ex.exception.status_code,503)

if __name__=="__main__":
    unittest.main()
