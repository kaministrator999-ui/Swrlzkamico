"""Client boundaries for restricted browser inspection, no real credentials."""
import contextlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import forge_chromium_qa as qa

ORIGIN=qa.ORIGIN
P="1"*32
OTHER="2"*32
GRANT="3"*32
TOKEN="swa2_"+"a"*32+"_"+GRANT+"_"+"b"*43
DEVICE="d"*43

class QAClientTests(unittest.TestCase):
    def test_request_allowlist(self):
        self.assertTrue(qa.permitted(ORIGIN+"/forge/qa","GET",[P]))
        self.assertTrue(qa.permitted(ORIGIN+"/api/forge/qa/profile","GET",[P]))
        self.assertTrue(qa.permitted(ORIGIN+"/api/forge/qa/project?projectId="+P,"GET",[P]))
        for url in (ORIGIN+"/api/account/me",ORIGIN+"/api/forge/agent/project",
                    ORIGIN+"/api/forge/qa/project",ORIGIN+"/api/forge/qa/project?projectId="+OTHER,
                    ORIGIN+"/api/forge/qa/project?projectId="+P+"&projectId="+P,
                    ORIGIN+"/api/forge/qa/project?projectId="+P+"&next=x",
                    ORIGIN+"/forge/qa?x=1","https://untrusted.example/forge/qa"):
            self.assertFalse(qa.permitted(url,"GET",[P]))
        for method in ("POST","PUT","PATCH","DELETE","HEAD"):
            self.assertFalse(qa.permitted(ORIGIN+"/api/forge/qa/profile",method,[P]))

    def test_owner_pairing_private_state(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            out=io.StringIO()
            replies=[(200,json.dumps({"deviceCode":DEVICE,"userCode":"ABCDE-FG234","expiresIn":300}).encode(),{}),
                     (200,json.dumps({"accessToken":TOKEN,"grantId":GRANT,"projects":[P],"scopes":["qa.view"],"persistent":False,"refreshToken":None,"accessUntil":time.time()+3600}).encode(),{})]
            with patch.object(qa,"STATE",state),patch.object(qa.transport,"request",side_effect=replies),contextlib.redirect_stdout(out):
                qa.start();qa.finish()
                s=qa.transport.read_state(state)
                self.assertEqual(s["accessToken"],TOKEN);self.assertEqual(s["projects"],[P])
                self.assertEqual(state.stat().st_mode&0o777,0o600)
                self.assertNotIn("deviceCode",s)
            self.assertIn("ABCDE-FG234",out.getvalue())
            self.assertNotIn(DEVICE,out.getvalue());self.assertNotIn(TOKEN,out.getvalue())

    def test_owner_invitation_claim(self):
        invite="swi2_"+"i"*43
        grant={"accessToken":TOKEN,"grantId":GRANT,"projects":[P],"scopes":["qa.view"],"persistent":False,"refreshToken":None,"accessUntil":time.time()+3600}
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            output=io.StringIO()
            with patch.object(qa,"STATE",state),patch.object(qa.transport,"read_invitation",return_value=invite),patch.object(qa.transport,"request",return_value=(200,json.dumps(grant).encode(),{})) as request,contextlib.redirect_stdout(output):
                qa.claim()
                self.assertEqual(request.call_args.args,("/connections/invitations/claim","POST",{"invitationCode":invite,"kind":"chromium"}))
            self.assertEqual(qa.transport.read_state(state)["projects"],[P])
            self.assertNotIn(invite,output.getvalue())
            self.assertNotIn(invite,state.read_text())
            with self.assertRaises(qa.transport.ClientError):
                qa.accept_grant({**grant,"persistent":True})

    def test_screenshot_is_private_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"private"/"fixture.png"
            qa.private_image(path,b"fixture")
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):qa.private_image(path,b"replacement")
            self.assertEqual(path.read_bytes(),b"fixture")

if __name__=="__main__":unittest.main()
