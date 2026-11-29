#!/usr/bin/env python3
"""Read-only inventory of selected GitHub OAuth functions, no credential values."""
import ast,hashlib,json,re
from pathlib import Path
root=Path("/srv/swrlz/staging/chat-ovh-preview")
p=root/"github_connection.py"
assert p.is_file() and p.resolve().is_relative_to(root.resolve()) and p.stat().st_size<3000000
raw=p.read_bytes()
print("GITHUB_OAUTH_SOURCE_SHA256",hashlib.sha256(raw).hexdigest())
tree=ast.parse(raw)
selected={"_settings","_config","_google","_origin_guard","_redis","_user_key","_state_key","_load","_save","status","start","callback","disconnect","choose_repository"}
safe=set("""client_id client_secret callback_url encryption_key redis_url redis_token token access_token user_id owner owner_id state code error access scope scopes login avatar_url default_repo repo repository id name ok connected configured missing expires_at created_at GET SET DEL GETDEL EX NX XX PX EVAL HGET HSET HDEL Authorization Bearer Content-Type application/json Accept utf-8 ascii google: read write public_repo user:email repo github https://github.com/login/oauth/authorize https://github.com/login/oauth/access_token https://api.github.com /api/github/status /api/github/start /api/github/callback /api/github/disconnect /api/github/default-repo SWRLZ_GITHUB_OAUTH_CLIENT_ID SWRLZ_GITHUB_OAUTH_CLIENT_SECRET SWRLZ_GITHUB_OAUTH_CALLBACK_URL SWRLZ_GITHUB_ENCRYPTION_KEY UPSTASH_REDIS_REST_URL UPSTASH_REDIS_REST_TOKEN origin Origin referer Referer redirect_uri token_type success failure github_login github_id github_username expiresIn accessToken defaultRepo callback state_hash session_id google_id profile user account error_description""".split())
safe.update(["",":","/"," ","=","-","_",",","."])
class Redact(ast.NodeTransformer):
    def visit_Constant(self,node):
        if isinstance(node.value,bytes) or isinstance(node.value,str) and node.value not in safe:
            return ast.copy_location(ast.Constant("<redacted>"),node)
        return node
for n in ast.walk(tree):
    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in selected:
        print("OAUTH_FUNCTION",n.name)
        print(ast.unparse(Redact().visit(n)))
print("SWRLZ_GITHUB_OAUTH_CONTRACT_OK")
