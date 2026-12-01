"""Real disposable PostgreSQL checks of encrypted native project storage."""
import gzip,hashlib,json,os,secrets,unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from fastapi import FastAPI,HTTPException,Request
from fastapi.testclient import TestClient
from account_store import AccountStore
from station_account_adapter import StationStore
import forge_project_runtime as projects

def native(text):
    return json.dumps({"engine":"§E","version":11.552,"project":{"name":"private project","files":[{"path":"a.js","text":text}]},"editor":{"selection":"a"},"scene":{"actors":[{"id":"a","geometry":text}]}},ensure_ascii=False,separators=(",",":")).encode()

@unittest.skipUnless(os.environ.get("SWRLZ_TEST_POSTGRES_DSN"),"Disposable PostgreSQL required")
class ProjectRuntimeTests(unittest.TestCase):
    def setUp(self):
        store=AccountStore(os.environ["SWRLZ_TEST_POSTGRES_DSN"],{"test-key":secrets.token_bytes(32)},"test-key")
        self.runtime=StationStore(store)
        self.alice="google:fixture-"+secrets.token_hex(12)
        self.bob="google:fixture-"+secrets.token_hex(12)
        for owner in (self.alice,self.bob):store.resolve_verified_subject(owner[7:])
        p=patch.object(projects,"_runtime",return_value=self.runtime)
        p.start();self.addCleanup(p.stop)

    def expect(self,status,fn):
        with self.assertRaises(HTTPException) as e:fn()
        self.assertEqual(e.exception.status_code,status)

    def begin(self,raw,*,previous=None,codec="identity",owner=None):
        owner=owner or self.alice
        data=gzip.compress(raw,mtime=0) if codec=="gzip" else raw
        body={"name":"Fixture project","expectedRevision":previous["revision"] if previous else 0,
            "codec":codec,"rawBytes":len(raw),"encodedBytes":len(data),
            "rawSha256":hashlib.sha256(raw).hexdigest(),"encodedSha256":hashlib.sha256(data).hexdigest()}
        if previous:body["projectId"]=previous["id"]
        return projects.begin_upload(owner,body),data

    def stage(self,raw,**kwargs):
        owner=kwargs.get("owner") or self.alice
        plan,data=self.begin(raw,**kwargs)
        for i in range(plan["parts"]):
            part=data[i*projects.PART_BYTES:(i+1)*projects.PART_BYTES]
            receipt=projects.put_part(owner,plan["uploadId"],i,part)
            self.assertTrue(receipt["confirmed"])
            self.assertEqual(projects.put_part(owner,plan["uploadId"],i,part),receipt)
        return plan

    def save(self,raw,**kwargs):
        owner=kwargs.get("owner") or self.alice
        plan=self.stage(raw,**kwargs)
        result=projects.commit_upload(owner,plan["uploadId"])
        self.assertTrue(result["durable"])
        self.assertEqual(projects.commit_upload(owner,plan["uploadId"])["project"],result["project"])
        return result["project"]

    def test_native_exact_multiple_parts_encryption_and_isolation(self):
        raw=native("private-geometry-"+"a"*projects.PART_BYTES)
        saved=self.save(raw)
        self.assertEqual(projects.load_project(self.alice,saved["id"]),(raw,saved))
        self.assertEqual(projects.list_projects(self.alice)["projects"],[saved])
        self.assertEqual(projects.list_projects(self.bob)["projects"],[])
        self.expect(404,lambda:projects.load_project(self.bob,saved["id"]))
        self.expect(404,lambda:projects.delete_project(self.bob,saved["id"],1))
        store=self.runtime.store
        owner=self.runtime._lookup(self.alice)
        with store._connection() as conn:
            store._scope(conn,owner)
            rows=conn.execute("SELECT ciphertext FROM swrlz_account.record WHERE owner_id=%s",(owner,)).fetchall()
        self.assertGreater(len(rows),1)
        self.assertTrue(all(b"private-geometry" not in bytes(row[0]) for row in rows))

    def test_concurrent_revision_cas_and_preserved_native_bytes(self):
        old=self.save(native("old"),codec="gzip")
        raw_a,raw_b=native("new-a"),native("new-b")
        a=self.stage(raw_a,previous=old,codec="gzip")
        b=self.stage(raw_b,previous=old,codec="gzip")
        def commit(plan):
            try:return projects.commit_upload(self.alice,plan["uploadId"])["project"]
            except HTTPException as e:return e.status_code
        with ThreadPoolExecutor(max_workers=2) as ex:
            results=list(ex.map(commit,[a,b]))
        self.assertEqual(sum(isinstance(x,dict) for x in results),1)
        self.assertIn(409,results)
        raw,meta=projects.load_project(self.alice,old["id"])
        self.assertEqual(meta["revision"],2)
        self.assertIn(raw,(raw_a,raw_b))
        self.expect(409,lambda:projects.delete_project(self.alice,old["id"],1))
        projects.delete_project(self.alice,old["id"],2)
        self.expect(404,lambda:projects.load_project(self.alice,old["id"]))

    def test_incomplete_and_invalid_projects_do_not_publish(self):
        plan,data=self.begin(native("incomplete"))
        self.expect(409,lambda:projects.commit_upload(self.alice,plan["uploadId"]))
        self.assertEqual(projects.list_projects(self.alice)["projects"],[])
        self.expect(404,lambda:projects.put_part(self.bob,plan["uploadId"],0,data))
        projects.cancel_upload(self.alice,plan["uploadId"])
        bad=self.stage(b'{"engine":"not-complete"}')
        self.expect(400,lambda:projects.commit_upload(self.alice,bad["uploadId"]))
        self.assertEqual(projects.list_projects(self.alice)["projects"],[])

    def test_http_auth_and_exact_owner(self):
        app=FastAPI()
        def auth(req):
            return ("fixture",{"id":self.alice}) if req.headers.get("X-Fixture")=="yes" else (None,None)
        def guard(req):
            if req.headers.get("Origin")!="https://swrlz-chat.duckdns.org:8443":raise HTTPException(403)
        projects.install(app,auth,guard)
        c=TestClient(app)
        self.assertEqual(c.get("/api/forge/projects").status_code,401)
        self.assertEqual(c.get("/api/forge/projects",headers={"X-Fixture":"yes"}).json()["projects"],[])
        self.assertEqual(c.post("/api/forge/projects/uploads",json={},headers={"X-Fixture":"yes"}).status_code,403)

if __name__=="__main__":unittest.main()
