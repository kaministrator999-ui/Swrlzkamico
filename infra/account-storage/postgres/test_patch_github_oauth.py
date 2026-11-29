import ast
import unittest
from patch_github_oauth import patch_source
SAMPLE="""from __future__ import annotations
_CONFIG_KEYS={"client":"ID","secret":"SECRET","callback":"CALLBACK","fernet":"KEY","redis":"REDIS","redis_token":"TOKEN"}
def _settings(): return {}
def _config():
    return _settings()
def _redis(c,*args):
    return network(c,*args)
def _load(c,user_id):
    return _redis(c,'GET',_user_key(user_id))
def _save(c,user_id,item):
    payload={'owner':user_id,'token':item['token'],'githubId':int(item['githubId']),'login':str(item['login']),'repo':item.get('repo'),'scopes':item.get('scopes'),'connectedAt':0}
    return _redis(c,'SET',_user_key(user_id),payload)
def status(request):
    settings=_settings()
    missing=[name for field,name in _CONFIG_KEYS.items() if not settings[field]]
    return missing
@router.get('/api/github/start')
def start(request):
    return _redis(c,'SET',_state_key(state),json.dumps(one_time),'EX',600,'NX')
@router.get('/api/github/callback')
def callback(request):
    return _redis(c,'GETDEL',_state_key(state))
@router.post('/api/github/disconnect')
def disconnect(request):
    return _redis(c,'DEL',_user_key(user_id))
def _github_command(c,key):
    return _redis(c,'GETDEL',key)
"""
class OAuthPatchTests(unittest.TestCase):
    def test_exact_storage_seams(self):
        out=patch_source(SAMPLE,verify_hash=False)
        self.assertIn("import github_oauth_runtime as _pg_oauth",out)
        self.assertIn("_pg_oauth.save_state(user_id, state, one_time)",out)
        self.assertIn("_pg_oauth.consume_state_json(user_id, state)",out)
        self.assertIn("_pg_oauth.disconnect(user_id)",out)
        self.assertIn("field in ('client','secret','callback')",out)
        a={n.name:ast.dump(n) for n in ast.parse(SAMPLE).body if isinstance(n,ast.FunctionDef)}
        b={n.name:ast.dump(n) for n in ast.parse(out).body if isinstance(n,ast.FunctionDef)}
        for name in ("_settings","_github_command"): self.assertEqual(a[name],b[name])
        self.assertIn("LEGACY_REDIS_STORAGE_UNAVAILABLE",out)
        self.assertIn("@router.get('/api/github/start')",out)
    def test_drift_rejected(self):
        with self.assertRaises(ValueError): patch_source(SAMPLE)
