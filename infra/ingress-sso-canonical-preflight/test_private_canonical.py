"""Synthetic upstream only; actual canonical URL/cert/SNI/Unix transport no public traffic."""
import asyncio, hashlib, os, tempfile
from pathlib import Path
from aiohttp import web
import private_canonical as pc

async def fixture(req):
 # Stage adapter must generate the exact canonical upstream origin, not spoofed input.
 assert req.headers.get('Host')=='swrlz-chat.duckdns.org:8443'
 assert req.headers.get('X-Forwarded-Proto')=='https' and req.headers.get('X-Forwarded-Port')=='8443'
 assert '__Host-stage-' not in req.headers.get('Cookie','')
 assert not req.headers.get('Authorization','').lower().startswith('basic ')
 if req.path=='/':return web.Response(text='<html><script src="/forge/embed-client.js"></script></html>',content_type='text/html')
 if req.path=='/forge/embed-client.js':return web.Response(text='/* fixture broker */'*100,content_type='text/javascript')
 if req.path=='/forge/login':return web.Response(text='<title>Fixture Google link page</title>',content_type='text/html')
 if req.path=='/api/account/status':return web.json_response({'durable':True,'googleClientId':'synthetic-only','authority':'encrypted-postgres-google-account-chat'})
 if req.path=='/api/account/me':return web.Response(status=401,text='Application auth required')
 raise AssertionError('Unapproved upstream route reached fixture')

async def main():
 old=pc.CHAT_UPSTREAM;pc.CHAT_UPSTREAM='http://127.0.0.1:18476'
 a=web.Application();a.router.add_get('/{tail:.*}',fixture);runner=web.AppRunner(a,access_log=None);await runner.setup();await web.TCPSite(runner,'127.0.0.1',18476).start()
 try:
  with tempfile.TemporaryDirectory(prefix='private-canonical-') as tmp:
   p=Path(tmp);os.chmod(p,0o700);root=p/'fixture';root.mkdir();pins={}
   for i,rel in enumerate(pc.pin_manifest()):
    f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);data=(b'<html>fixture engine</html>' if rel=='index.html' else (b'fixture-'+rel.encode())*100);f.write_bytes(data);pins[rel]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
   static=pc.snapshot(root,p/'stage',pins)
   # Explicit mismatch and symlink denial before any listener.
   bad={k:dict(v) for k,v in pins.items()};bad['index.html']['sha256']='0'*64
   try:pc.snapshot(root,p/'bad',bad);raise AssertionError('bad pin passed')
   except pc.GateError as exc:assert str(exc)=='ENGINE_ASSET_SHA_MISMATCH'
   assert not (p/'engine.sock').exists()
   result=await pc.verify_private(p,static,pins,fixture=True)
   assert result['canonical_tls_verified'] and result['one_synthetic_login'] and result['engine_assets']==11
   assert not any((p/x).exists() for x in ('engine.sock','chat.sock','login.sock','exchange.sock'))
   print('PRIVATE_CANONICAL_UNIX_TLS_FIXTURE_PASS',result)
 finally:pc.CHAT_UPSTREAM=old;await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
