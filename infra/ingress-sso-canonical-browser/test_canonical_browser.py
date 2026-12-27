"""Actual sealed Engine browser + canonical broker source against synthetic Chat backend."""
import argparse,asyncio,hashlib,os,shutil,subprocess,tempfile
from pathlib import Path
from aiohttp import web
import private_canonical as pc
import canonical_browser as cb

def prepare(root,source,pins):
 overlay=source/'.deploy/engine-runtime/payload/overlay';tracked=subprocess.check_output(['git','-C',str(source),'ls-files','-z']).decode().split('\0')
 for rel,meta in pins.items():
  paths=[overlay/rel]+[source/x for x in tracked if x.endswith('/'+rel) or x==rel]
  data=None
  for p in paths:
   if p.is_file() and p.stat().st_size==meta['bytes']:
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()==meta['sha256']:data=b;break
  if data is None:raise RuntimeError('SEALED_ENGINE_FIXTURE_PIN_NOT_FOUND: '+rel)
  f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)

async def main(source,chrome):
 broker=(source/'infra/account-storage/postgres/forge_embed_client.js').read_bytes();popup=(source/'infra/account-storage/postgres/forge_connect.html').read_bytes();old=pc.CHAT_UPSTREAM;pc.CHAT_UPSTREAM='http://127.0.0.1:18476'
 async def fixture(req):
  assert req.headers.get('Host')=='swrlz-chat.duckdns.org:8443' and '__Host-stage-' not in req.headers.get('Cookie','')
  if req.path=='/':return web.Response(text='<!doctype html><html><head><title>Canonical broker source fixture</title></head><body><script src="/forge/embed-client.js"></script></body></html>',content_type='text/html')
  if req.path=='/forge/embed-client.js':return web.Response(body=broker,content_type='text/javascript')
  if req.path=='/forge/login':return web.Response(body=popup,content_type='text/html')
  if req.path=='/api/account/status':return web.json_response({'durable':True,'googleClientId':'synthetic-stage-only','authority':'encrypted-postgres-google-account-chat'})
  if req.path=='/api/account/me':return web.Response(status=401,text='Application authentication required')
  raise AssertionError('Unapproved live route forwarded')
 a=web.Application();a.router.add_get('/{tail:.*}',fixture);runner=web.AppRunner(a,access_log=None);await runner.setup();await web.TCPSite(runner,'127.0.0.1',18476).start()
 try:
  with tempfile.TemporaryDirectory(prefix='canonical-browser-ci-') as tmp:
   d=Path(tmp);os.chmod(d,0o700);root=d/'fixture';root.mkdir();pins=pc.pin_manifest();prepare(root,source,pins);static=pc.snapshot(root,d/'snapshot',pins)
   result=await cb.browser_probe(d,static,pins,chromium=chrome,fixture=True);assert result['canonical_browser_engine_guest'] and result['canonical_chat_frame_broker'] and result['one_synthetic_login'];assert not any((d/x).exists() for x in ('engine.sock','chat.sock','login.sock','exchange.sock'));print('CANONICAL_BROWSER_EXACT_ENGINE_REAL_BROKER_FIXTURE_PASS',result)
 finally:pc.CHAT_UPSTREAM=old;await runner.cleanup()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--sealed-source',type=Path,required=True);p.add_argument('--chromium',required=True);args=p.parse_args();asyncio.run(main(args.sealed_source.resolve(),args.chromium))
