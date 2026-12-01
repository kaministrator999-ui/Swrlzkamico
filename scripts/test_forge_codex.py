import contextlib,hashlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import forge_codex as c

DEVICE="a"*43
TOKEN="sfa1_"+"b"*43
PROJECT="1"*32
GRANT="2"*32
class CodexClientTest(unittest.TestCase):
    def test_start_finish_pull_write_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d)/"private"/"session.json"
            output=io.StringIO()
            raw=b'{"engine":"E","version":1,"project":{},"editor":{},"scene":{}}'
            digest=hashlib.sha256(raw).hexdigest()
            replies=[(200,json.dumps({"deviceCode":DEVICE,"userCode":"ABCDE-FG234","verificationUri":c.ORIGIN+"/forge/agent","expiresIn":300}).encode(),{}),
                     (202,b'{"status":"authorization_pending"}',{}),
                     (200,json.dumps({"accessToken":TOKEN,"projectId":PROJECT,"grantId":GRANT,"scopes":["project.read"],"expiresIn":3600}).encode(),{}),
                     (200,raw,{"X-SWRLZ-Project-SHA256":digest,"X-SWRLZ-Project-Revision":"1"})]
            with patch.object(c,"request",side_effect=replies) as request,patch.object(c,"write_state",side_effect=lambda data:c_write(data,state)),patch.object(c,"read_state",side_effect=lambda:c_read(state)),contextlib.redirect_stdout(output):
                c.start();c.finish();c.finish()
                dest=Path(d)/"native.json";c.pull(dest)
                self.assertEqual(dest.read_bytes(),raw)
                with self.assertRaises(c.ClientError):c.push(dest,1)
                self.assertEqual(request.call_count,4)
                self.assertEqual(state.stat().st_mode&0o777,0o600)
            self.assertIn("ABCDE-FG234",output.getvalue())
            self.assertNotIn(DEVICE,output.getvalue());self.assertNotIn(TOKEN,output.getvalue())
    def test_write_verified_receipt(self):
        raw=b'{"engine":"E","version":1,"project":{},"editor":{},"scene":{}}'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"native.json";p.write_bytes(raw)
            with patch.object(c,"active",return_value={"projectId":PROJECT,"accessToken":TOKEN,"scopes":["project.read","project.write"]}),patch.object(c,"request",return_value=(200,json.dumps({"durable":True,"project":{"id":PROJECT,"revision":2,"rawSha256":hashlib.sha256(raw).hexdigest()}}).encode(),{})) as r,contextlib.redirect_stdout(io.StringIO()):
                c.push(p,1)
                self.assertEqual(r.call_args.kwargs["revision"],1)
            with patch.object(c,"active",return_value={"projectId":PROJECT,"accessToken":TOKEN,"scopes":["project.read","project.write"]}),patch.object(c,"request",return_value=(200,b'{"durable":true,"project":{}}',{})):
                with self.assertRaises(c.ClientError):c.push(p,1)
c_read=c.read_state
c_write=c.write_state
if __name__=="__main__":unittest.main()
