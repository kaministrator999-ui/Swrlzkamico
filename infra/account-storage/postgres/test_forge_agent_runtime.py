"""Device-code consent and selected-project authorization boundary fixtures."""
import hashlib,json,secrets,unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from fastapi import FastAPI,Request,HTTPException
from fastapi.testclient import TestClient
import forge_agent_runtime as agent

OWNER="google:fixture-alice"
OTHER="google:fixture-bob"
PROJECT="a"*32
OTHER_PROJECT="b"*32
ROOT={"Origin":agent.ORIGIN,"X-Fixture-Owner":"alice"}
BOB={"Origin":agent.ORIGIN,"X-Fixture-Owner":"bob"}
RAW=json.dumps({"engine":"§E","version":11.552,"project":{"name":"fixture"},"editor":{},"scene":{"actors":[]}}).encode()
META={"id":PROJECT,"name":"Fixture project","revision":1,"rawSha256":hashlib.sha256(RAW).hexdigest()}

class AgentGrantTests(unittest.TestCase):
    def setUp(self):
        with agent._lock:
            for x in (agent._pending,agent._codes,agent._grants,agent._attempts):x.clear()
        self.users={"sid-a":{"id":OWNER},"sid-b":{"id":OTHER}}
        app=FastAPI()
        def legacy(req):
            sid={"alice":"sid-a","bob":"sid-b"}.get(req.headers.get("X-Fixture-Owner"))
            return sid,self.users.get(sid)
        agent.install(app,legacy,self.users.get)
        @app.get("/fixture/normal-account")
        def ordinary(request:Request):
            _,user=legacy(request)
            if not user:raise HTTPException(401)
            return user
        self.c=TestClient(app)
        p=patch.object(agent,"POLL_INTERVAL",0);p.start();self.addCleanup(p.stop)
        p=patch.object(agent.projects,"list_projects",side_effect=lambda owner:{"projects":[META] if owner==OWNER else [{"id":OTHER_PROJECT,"name":"other","revision":1}]});p.start();self.addCleanup(p.stop)
        p=patch.object(agent.projects,"load_project",side_effect=lambda owner,pid:(RAW,META) if (owner,pid)==(OWNER,PROJECT) else (_ for _ in ()).throw(HTTPException(404)));p.start();self.addCleanup(p.stop)

    def start(self,write=False):
        r=self.c.post("/api/forge/agent/device/start",json={"agentName":"Codex fixture","scopes":["project.read","project.write"] if write else ["project.read"]})
        self.assertEqual(r.status_code,200,r.text)
        return r.json()

    def approve(self,d,scopes=None,project=PROJECT,headers=ROOT):
        return self.c.post("/api/forge/agent/device/approve",headers=headers,json={"userCode":d["userCode"],"projectId":project,"scopes":scopes or ["project.read"]})

    def redeem(self,d):
        return self.c.post("/api/forge/agent/device/token",json={"deviceCode":d["deviceCode"]})

    def grant(self,write=False):
        d=self.start(write)
        self.assertEqual(self.approve(d,["project.read","project.write"] if write else None).status_code,200)
        r=self.redeem(d);self.assertEqual(r.status_code,200,r.text)
        data=r.json()
        return data,{"X-Swrlz-Agent-Session":data["accessToken"]}

    def test_optional_approval_and_scope_isolation(self):
        d=self.start(write=True)
        self.assertEqual(self.redeem(d).status_code,202)
        self.assertEqual(self.c.post("/api/forge/agent/device/inspect",json={"userCode":d["userCode"]},headers={"Origin":agent.ORIGIN}).status_code,401)
        self.assertEqual(self.approve(d,headers=BOB).status_code,404)
        self.assertEqual(self.approve(d,headers={**ROOT,"Origin":"https://untrusted.example"}).status_code,403)
        r=self.c.post("/api/forge/agent/device/inspect",json={"userCode":d["userCode"]},headers=ROOT)
        self.assertEqual(r.json()["requested"],["project.read","project.write"])
        self.assertEqual(self.approve(d).status_code,200)
        r=self.redeem(d);self.assertEqual(r.status_code,200)
        data=r.json();headers={"X-Swrlz-Agent-Session":data["accessToken"]}
        self.assertEqual(data["scopes"],["project.read"])
        self.assertEqual(self.redeem(d).status_code,404)
        self.assertEqual(self.c.get("/api/forge/agent/project",headers=headers).content,RAW)
        self.assertEqual(self.c.put("/api/forge/agent/project",headers={**headers,"If-Match":"1","Content-Type":"application/json"},content=RAW).status_code,403)
        self.assertEqual(self.c.get("/fixture/normal-account",headers=headers).status_code,401)
        self.assertEqual(self.c.get("/api/forge/agent/grants",headers=BOB).json()["grants"],[])
        self.assertEqual(self.c.post("/api/forge/agent/grants/revoke",json={"grantId":data["grantId"]},headers=BOB).status_code,404)
        self.assertEqual(self.c.post("/api/forge/agent/grants/revoke",json={"grantId":data["grantId"]},headers=ROOT).status_code,200)
        self.assertEqual(self.c.get("/api/forge/agent/session",headers=headers).status_code,401)

    def test_write_requires_explicit_consent_and_selected_revision(self):
        d=self.start()
        self.assertEqual(self.approve(d,["project.read","project.write"]).status_code,403)
        data,headers=self.grant(write=True)
        self.assertEqual(self.c.put("/api/forge/agent/project",headers={**headers,"If-Match":"2","Content-Type":"application/json"},content=RAW).status_code,409)
        with patch.object(agent.projects,"begin_upload",return_value={"uploadId":"c"*32,"parts":1}) as begin,patch.object(agent.projects,"put_part",return_value={"confirmed":True}) as part,patch.object(agent.projects,"commit_upload",return_value={"durable":True,"project":{**META,"revision":2}}) as commit:
            r=self.c.put("/api/forge/agent/project",headers={**headers,"If-Match":"1","Content-Type":"application/json"},content=RAW)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(begin.call_args.args[0],OWNER)
            self.assertEqual(begin.call_args.args[1]["projectId"],PROJECT)
            self.assertEqual(begin.call_args.args[1]["expectedRevision"],1)
            self.assertEqual(part.call_args.args,(OWNER,"c"*32,0,RAW))
            self.assertEqual(commit.call_args.args,(OWNER,"c"*32))

    def test_single_use_revocation_expiry_denial(self):
        d=self.start();self.assertEqual(self.approve(d).status_code,200)
        with ThreadPoolExecutor(max_workers=2) as ex:
            results=list(ex.map(lambda _:self.redeem(d).status_code,[0,1]))
        self.assertEqual(results.count(200),1)
        data,headers=self.grant()
        del self.users["sid-a"]
        self.assertEqual(self.c.get("/api/forge/agent/project",headers=headers).status_code,401)
        self.users["sid-a"]={"id":OWNER}
        d=self.start()
        self.assertEqual(self.c.post("/api/forge/agent/device/deny",headers=ROOT,json={"userCode":d["userCode"]}).status_code,200)
        self.assertEqual(self.redeem(d).status_code,403)
        d=self.start()
        with agent._lock:agent._pending[agent.digest(d["deviceCode"])]["expiresAt"]=0
        self.assertEqual(self.redeem(d).status_code,404)

if __name__=="__main__":unittest.main()
