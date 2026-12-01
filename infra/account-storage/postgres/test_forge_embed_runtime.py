"""Controlled identity tests; never use a real Google credential or production account."""
import base64
import hashlib
import secrets
import unittest
from fastapi import FastAPI, Request, HTTPException
from fastapi.testclient import TestClient
import forge_embed_runtime as forge

ORIGIN = forge.CHAT_ORIGIN
PARENT = next(iter(forge.PARENT_ORIGINS))
ROOT = "a" * 32
ROOT2 = "b" * 32
USER = {"id":"google:synthetic-a","displayName":"Fixture A"}
USER2 = {"id":"google:synthetic-b","displayName":"Fixture B"}
HEADERS = {"Origin":ORIGIN}
BIND = {"parentOrigin":PARENT,"hostId":"h"*32,"channelId":"c"*32}

def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode()

class SharedLoginTest(unittest.TestCase):
    def setUp(self):
        forge._records.clear()
        self.users = {ROOT:USER,ROOT2:USER2}
        app = FastAPI()
        def legacy(request):
            sid=request.cookies.get("fixture")
            return sid,self.users.get(sid)
        forge.install(app,legacy,self.users.get)
        @app.get("/fixture/account")
        def identity(request: Request):
            sid,user=forge.resolve_account(request)
            if sid is None:
                sid,user=legacy(request)
            if not user: raise HTTPException(401)
            return {"id":user["id"]}
        self.client=TestClient(app)
        self.verifier=secrets.token_urlsafe(48)

    def start(self):
        r=self.client.post("/api/forge/embed/pair",json={**BIND,"challenge":challenge(self.verifier)},headers=HEADERS)
        self.assertEqual(r.status_code,200,r.text)
        self.assertNotIn("token",r.json())
        return r.json()["pairId"]

    def approve(self,pair,sid=ROOT):
        return self.client.post("/api/forge/embed/pair/approve",json={"pairId":pair,**BIND},headers=HEADERS,cookies={"fixture":sid})

    def exchange(self,pair,verifier=None,**changes):
        return self.client.post("/api/forge/embed/pair/exchange",json={"pairId":pair,"verifier":verifier or self.verifier,"hostId":BIND["hostId"],"channelId":BIND["channelId"],**changes},headers=HEADERS)

    def test_normal_google_popup_no_code_and_same_owner(self):
        p=self.start()
        self.assertEqual(self.exchange(p).status_code,409)
        self.assertEqual(self.approve(p,"unknown").status_code,401)
        self.assertEqual(self.approve(p).status_code,200)
        self.assertEqual(self.exchange(p,"x"*64).status_code,401)
        self.assertEqual(self.exchange(p,channelId="z"*32).status_code,403)
        r=self.exchange(p)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["user"]["id"],USER["id"])
        header={"X-Swrlz-Forge-Session":"Bearer "+r.json()["token"]}
        self.assertEqual(self.client.get("/fixture/account",headers=header,cookies={"fixture":ROOT2}).json()["id"],USER["id"])
        self.assertEqual(self.exchange(p).status_code,404)
        del self.users[ROOT]
        self.assertEqual(self.client.get("/fixture/account",headers=header,cookies={"fixture":ROOT2}).status_code,401)
        self.assertEqual(self.client.get("/fixture/account",cookies={"fixture":ROOT2}).json()["id"],USER2["id"])

    def test_origin_and_invalid_token(self):
        self.assertEqual(self.client.post("/api/forge/embed/pair",json={**BIND,"challenge":challenge(self.verifier)},headers={"Origin":"https://untrusted.example"}).status_code,403)
        self.assertEqual(self.client.post("/api/forge/embed/pair",json={**BIND,"parentOrigin":"https://untrusted.example","challenge":challenge(self.verifier)},headers=HEADERS).status_code,403)
        self.assertEqual(self.client.get("/fixture/account",headers={"X-Swrlz-Forge-Session":"Bearer invalid"},cookies={"fixture":ROOT}).status_code,401)
        # Basic Auth belongs to ingress, not the application embed credential.
        self.assertEqual(self.client.get("/fixture/account",headers={"Authorization":"Basic Zml4dHVyZQ=="},cookies={"fixture":ROOT}).json()["id"],USER["id"])

    def test_expiry_and_revocation(self):
        p=self.start()
        self.assertEqual(self.approve(p).status_code,200)
        token=self.exchange(p).json()["token"]
        headers={**HEADERS,"X-Swrlz-Forge-Session":"Bearer "+token}
        self.assertEqual(self.client.post("/api/forge/embed/logout",headers=headers).status_code,200)
        self.assertEqual(self.client.get("/fixture/account",headers=headers).status_code,401)
        p=self.start()
        with forge._records_lock:
            key=forge._key("pair",p)
            raw,_=forge._records[key]
            forge._records[key]=(raw,0)
        self.assertEqual(self.approve(p).status_code,404)

if __name__=="__main__": unittest.main()
