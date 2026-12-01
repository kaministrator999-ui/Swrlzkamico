"""Synthetic HTTP-level owner approval, scope and legacy compatibility checks."""
import hashlib
import unittest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from unittest.mock import patch
import forge_agent_runtime as legacy
import forge_connection_runtime as runtime
from forge_connection_policy import Grants, Denied, ACCESS_TTL
from test_forge_connection_policy import MemoryCAS, OWNER, OTHER, P1, P2

PREFIX="/api/forge/connections"
ROOT={"Origin":legacy.ORIGIN,"X-Fixture-Owner":"alice"}
BOB={"Origin":legacy.ORIGIN,"X-Fixture-Owner":"bob"}
RAW=b'{"engine":"fixture","scene":{"actors":[]}}'
META={"id":P1,"name":"Selected synthetic project","revision":1,"rawSha256":hashlib.sha256(RAW).hexdigest()}

class Owners(MemoryCAS):
    def resolve_owner(self,google):
        result={"google:alice":OWNER.hex,"google:bob":OTHER.hex}.get(google)
        if result not in self.owners:raise Denied("Unknown owner")
        return result
    def google_owner(self,owner):
        result={OWNER.hex:"google:alice",OTHER.hex:"google:bob"}.get(owner)
        if owner not in self.owners or result is None:raise Denied("Unknown owner")
        return result

class Projects:
    def list_projects(self,owner):
        return {"projects":[META] if owner=="google:alice" else [{"id":P2,"name":"Other","revision":1}]}
    def load_project(self,owner,pid):
        if owner!="google:alice" or pid!=P1:raise HTTPException(404)
        return RAW,META

class ConnectionRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.t=1000
        self.owners=Owners()
        self.users={"sid-a":{"id":"google:alice"},"sid-b":{"id":"google:bob"}}
        self.grants=Grants(self.owners,lambda:self.t)
        self.projects=Projects()
        self.setup_app()
    def setup_app(self):
        app=FastAPI()
        def authenticate(req):
            sid={"alice":"sid-a","bob":"sid-b"}.get(req.headers.get("X-Fixture-Owner"))
            return sid,self.users.get(sid)
        runtime.install(app,grants=self.grants,owners=self.owners,projects=self.projects,
                        legacy_authenticate=authenticate,load_login=self.users.get,clock=lambda:self.t)
        legacy.install(app,authenticate,self.users.get,connection_grants=self.grants,connection_owners=self.owners)
        @app.get("/api/account/me")
        def ordinary(request:Request):
            if not authenticate(request)[1]:raise HTTPException(401)
            return {"ordinary":True}
        self.c=TestClient(app)
    def start(self,kind="chromium",persistent=False,scopes=None):
        r=self.c.post(PREFIX+"/device/start",json={"kind":kind,"persistent":persistent,
                      "scopes":scopes or (["qa.view"] if kind=="chromium" else ["project.read"])})
        self.assertEqual(r.status_code,200,r.text)
        return r.json()
    def approve(self,d,projects=None,scopes=None,persistent=False,headers=ROOT):
        return self.c.post(PREFIX+"/device/approve",headers=headers,json={"userCode":d["userCode"],
                     "projects":[P1] if projects is None else projects,"scopes":scopes or ["qa.view"],"persistent":persistent})
    def redeem(self,d):
        return self.c.post(PREFIX+"/device/token",json={"deviceCode":d["deviceCode"]})
    def connect(self,kind="chromium",persistent=False,projects=None,scopes=None):
        scopes=scopes or (["qa.view"] if kind=="chromium" else ["project.read"])
        d=self.start(kind,persistent,scopes)
        self.assertEqual(self.approve(d,projects,scopes,persistent).status_code,200)
        r=self.redeem(d);self.assertEqual(r.status_code,200,r.text)
        return r.json()

    def test_qa_real_routes_and_no_ordinary_login(self):
        a=self.connect()
        h={"X-Swrlz-QA-Session":a["accessToken"]}
        self.assertIsNone(a["refreshToken"])
        self.assertEqual(self.c.get("/api/forge/qa/profile",headers=h).json(),{"accountConnected":True,"mode":"view-only"})
        self.assertEqual(self.c.get("/api/forge/qa/projects",headers=h).json()["projects"][0]["id"],P1)
        self.assertEqual(self.c.get("/api/forge/qa/project",params={"projectId":P1},headers=h).content,RAW)
        self.assertEqual(self.c.get("/api/forge/qa/project",params={"projectId":P2},headers=h).status_code,403)
        self.assertEqual(self.c.put("/api/forge/qa/project",headers=h).status_code,405)
        self.assertEqual(self.c.get("/api/account/me",headers=h).status_code,401)
        self.assertEqual(self.c.get("/api/forge/agent/session",headers={"X-Swrlz-Agent-Session":a["accessToken"]}).status_code,403)
        self.assertEqual(self.c.get(PREFIX+"/grants",headers={**ROOT,**h}).status_code,403)
        self.assertEqual(self.c.post(PREFIX+"/grants/revoke",headers=BOB,json={"grantId":a["grantId"]}).status_code,403)
        self.assertEqual(self.c.post(PREFIX+"/grants/revoke",headers=ROOT,json={"grantId":a["grantId"]}).status_code,200)
        self.assertEqual(self.c.get("/api/forge/qa/profile",headers=h).status_code,403)

    def test_approval_requires_owner_and_exact_requested_permissions(self):
        d=self.start()
        self.assertEqual(self.redeem(d).status_code,202)
        self.assertEqual(self.approve(d,headers={"Origin":legacy.ORIGIN}).status_code,401)
        self.assertEqual(self.approve(d,headers={**ROOT,"Origin":"https://untrusted.example"}).status_code,403)
        self.assertEqual(self.approve(d,headers=BOB).status_code,404)
        self.assertEqual(self.approve(d,persistent=True).status_code,403)
        self.assertEqual(self.approve(d,scopes=["project.read"]).status_code,403)
        self.assertEqual(self.approve(d,projects=[]).status_code,200)
        self.t+=3
        a=self.redeem(d).json()
        self.assertEqual(self.redeem(d).status_code,404)
        h={"X-Swrlz-QA-Session":a["accessToken"]}
        self.assertEqual(self.c.get("/api/forge/qa/projects",headers=h).json(),{"projects":[]})
        self.assertEqual(self.c.get("/api/forge/qa/project",params={"projectId":P1},headers=h).status_code,403)

    def test_codex_renewal_restart_and_existing_project_handler(self):
        a=self.connect("codex",True)
        h={"X-Swrlz-Agent-Session":a["accessToken"]}
        with patch.object(legacy.projects,"load_project",self.projects.load_project):
            self.assertEqual(self.c.get("/api/forge/agent/project",headers=h).content,RAW)
        self.assertEqual(self.c.put("/api/forge/agent/project",headers=h).status_code,403)
        self.assertEqual(self.c.get("/api/forge/agent/project",params={"projectId":P2},headers=h).status_code,403)
        self.assertEqual(self.c.get("/api/forge/qa/profile",headers={"X-Swrlz-QA-Session":a["accessToken"]}).status_code,403)
        self.assertEqual(self.c.get("/api/account/me",headers=h).status_code,401)
        del self.users["sid-a"]  # persistent approval independent of old Google session
        self.t+=ACCESS_TTL
        self.grants=Grants(self.owners,lambda:self.t)
        self.setup_app()
        r=self.c.post(PREFIX+"/refresh",json={"refreshToken":a["refreshToken"]})
        self.assertEqual(r.status_code,200,r.text)
        b=r.json();self.assertEqual(b["grantId"],a["grantId"])
        self.assertEqual(self.c.post(PREFIX+"/refresh",json={"refreshToken":a["refreshToken"]}).status_code,403)
        with patch.object(legacy.projects,"load_project",self.projects.load_project):
            self.assertEqual(self.c.get("/api/forge/agent/project",headers={"X-Swrlz-Agent-Session":b["accessToken"]}).content,RAW)

    def test_owner_invitation_qa_claim_and_cancel(self):
        fields={"kind":"chromium","projects":[P1],"scopes":["qa.view"],"persistent":False}
        self.assertEqual(self.c.post(PREFIX+"/invitations",json=fields).status_code,403)
        self.assertEqual(self.c.post(PREFIX+"/invitations",headers=BOB,json=fields).status_code,404)
        r=self.c.post(PREFIX+"/invitations",headers=ROOT,json=fields)
        self.assertEqual(r.status_code,200,r.text)
        d=r.json();code=d["invitationCode"]
        self.assertNotIn(code,self.c.get(PREFIX+"/invitations",headers=ROOT).text)
        self.assertEqual(self.c.get(PREFIX+"/invitations",headers=BOB).json(),{"invitations":[]})
        self.assertEqual(self.c.post(PREFIX+"/invitations/cancel",headers=BOB,json={"invitationId":d["invitationId"]}).status_code,403)
        claim={"invitationCode":code,"kind":"chromium"}
        self.assertEqual(self.c.post(PREFIX+"/invitations/claim",json={**claim,"scopes":["project.write"]}).status_code,400)
        self.assertEqual(self.c.post(PREFIX+"/invitations/claim",json={**claim,"kind":"codex"}).status_code,403)
        r=self.c.post(PREFIX+"/invitations/claim",json=claim)
        self.assertEqual(r.status_code,200,r.text)
        a=r.json();self.assertEqual(a["scopes"],["qa.view"]);self.assertIsNone(a["refreshToken"])
        self.assertEqual(self.c.post(PREFIX+"/invitations/claim",json=claim).status_code,403)
        self.assertEqual(self.c.get("/api/account/me",headers={"X-Swrlz-QA-Session":a["accessToken"]}).status_code,401)
        d=self.c.post(PREFIX+"/invitations",headers=ROOT,json=fields).json()
        self.assertEqual(self.c.post(PREFIX+"/invitations/cancel",headers=ROOT,json={"invitationId":d["invitationId"]}).status_code,200)
        self.assertEqual(self.c.post(PREFIX+"/invitations/claim",json={"invitationCode":d["invitationCode"],"kind":"chromium"}).status_code,403)

    def test_owner_invitation_persistent_codex(self):
        fields={"kind":"codex","projects":[P1],"scopes":["project.read"],"persistent":True}
        d=self.c.post(PREFIX+"/invitations",headers=ROOT,json=fields).json()
        r=self.c.post(PREFIX+"/invitations/claim",json={"invitationCode":d["invitationCode"],"kind":"codex"})
        self.assertEqual(r.status_code,200,r.text)
        a=r.json();self.assertTrue(a["persistent"]);self.assertEqual(a["projects"],[P1])
        h={"X-Swrlz-Agent-Session":a["accessToken"]}
        self.assertEqual(self.c.put("/api/forge/agent/project",headers=h).status_code,403)
        self.t+=ACCESS_TTL
        r=self.c.post(PREFIX+"/refresh",json={"refreshToken":a["refreshToken"]})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["grantId"],a["grantId"])

if __name__=="__main__":unittest.main()
