"""Persistent client regression tests with synthetic credentials."""
import contextlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import forge_codex as c

OWNER="a"*32
GRANT="b"*32
P1="1"*32
P2="2"*32
DEVICE="d"*43
ACCESS="swa2_"+OWNER+"_"+GRANT+"_"+"a"*43
REFRESH="swr2_"+OWNER+"_"+GRANT+"_"+"r"*43
ACCESS2="swa2_"+OWNER+"_"+GRANT+"_"+"b"*43
REFRESH2="swr2_"+OWNER+"_"+GRANT+"_"+"s"*43

def reply(access=ACCESS,refresh=REFRESH,projects=None,scopes=None):
    return {"grantId":GRANT,"accessToken":access,"refreshToken":refresh,
            "accessUntil":time.time()+3600,"projects":projects or [P1,P2],
            "scopes":scopes or ["project.read"],"persistent":True}

class PersistentClientTests(unittest.TestCase):
    def test_approve_once_renew_and_select(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            original_read,original_write=c.read_state,c.write_state
            output=io.StringIO()
            replies=[(200,json.dumps({"deviceCode":DEVICE,"userCode":"ABCDE-FG234","expiresIn":300}).encode(),{}),
                     (200,json.dumps(reply()).encode(),{}),
                     (200,json.dumps(reply(ACCESS2,REFRESH2)).encode(),{})]
            with patch.object(c,"request",side_effect=replies) as request,patch.object(c,"read_state",side_effect=lambda:original_read(state)),patch.object(c,"write_state",side_effect=lambda value:original_write(value,state)),contextlib.redirect_stdout(output):
                c.start(persistent=True);c.finish()
                s=original_read(state);self.assertIsNone(s["projectId"])
                self.assertTrue(s["persistent"])
                c.select_project(P2)
                with self.assertRaises(c.ClientError):c.select_project("3"*32)
                s=original_read(state);s["expiresAt"]=time.time()-1;original_write(s,state)
                new=c.active()
                self.assertEqual(new["accessToken"],ACCESS2);self.assertEqual(new["refreshToken"],REFRESH2)
                self.assertEqual(new["projectId"],P2)
                self.assertEqual(c.active(),new)
                self.assertEqual(request.call_count,3)
                self.assertEqual(request.call_args.args[0],"/connections/refresh")
                self.assertEqual(state.stat().st_mode&0o777,0o600)
            for secret in (DEVICE,ACCESS,REFRESH,ACCESS2,REFRESH2):self.assertNotIn(secret,output.getvalue())
    def test_owner_invitation_claim(self):
        invite="swi2_"+"i"*43
        output=io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            original_write=c.write_state
            with patch.object(c,"read_invitation",return_value=invite),patch.object(c,"request",return_value=(200,json.dumps(reply()).encode(),{})) as request,patch.object(c,"write_state",side_effect=lambda value:original_write(value,state)),contextlib.redirect_stdout(output):
                c.claim()
                self.assertEqual(request.call_args.args,("/connections/invitations/claim","POST",{"invitationCode":invite,"kind":"codex"}))
            self.assertTrue(c.read_state(state)["persistent"])
            self.assertNotIn(invite,output.getvalue())
            self.assertNotIn(invite,state.read_text())

    def test_reject_refresh_scope_or_project_changes(self):
        prior=c.v2_state(reply(),{"requested":["project.read"]})
        for changed in (reply(ACCESS2,REFRESH2,projects=[P1]),reply(ACCESS2,REFRESH2,scopes=["project.read","project.write"])):
            with self.assertRaises(c.ClientError):c.v2_state(changed,prior)
        with self.assertRaises(c.ClientError):c.v2_state({**reply(),"refreshToken":"invalid"},{"requested":["project.read"]})
    def test_legacy_state_and_lock_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            with c.session_lock(state):
                c.write_state({"fixture":True},state)
                self.assertEqual(c.read_state(state),{"fixture":True})
                self.assertEqual((state.parent/"session.lock").stat().st_mode&0o777,0o600)
            (state.parent/"session.lock").chmod(0o644)
            with self.assertRaises(c.ClientError):
                with c.session_lock(state):pass

if __name__=="__main__":unittest.main()
