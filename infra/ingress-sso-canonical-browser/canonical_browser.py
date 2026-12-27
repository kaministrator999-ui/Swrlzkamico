"""Transient canonical browser preflight: fixed exact origins, no live app mutation."""
from __future__ import annotations
import asyncio,base64,hashlib,hmac,json,os,pwd,re,shutil,signal,ssl,subprocess,tempfile
from pathlib import Path
from aiohttp import web
import private_canonical as pc
from gateway import Gateway, Store, deny, token

HERE=Path(__file__).resolve().parent
ENGINE,CHAT,LOGIN=pc.ENGINE,pc.CHAT,pc.LOGIN
class BrowserGateway(pc.PrivateCanonicalGateway):
 def __init__(self,*a,**k):super().__init__(*a,**k);self.embed_pairs={'engine':'chat'}
 async def embed_accept(self,req,app):
  r=await super().embed_accept(req,app)
  if r.status==200:
   # Fixed actual Chat embedded entry, rather than #626's synthetic /private.
   r.text=r.text.replace('url=/private','url=/?forgeEmbed=1')
  return r
 async def proxy(self,req,app,raw,embedded=None):
  if app=='engine':return await super().proxy(req,app,raw,embedded=embedded)
  if app!='chat' or req.method not in ('GET','HEAD'):return deny(403)
  if req.path not in pc.CHAT_GET:return deny(404)
  if req.query and not (req.path=='/' and dict(req.query)=={'forgeEmbed':'1'}):return deny(403)
  return await Gateway.proxy(self,req,app,raw,embedded=embedded)
 # Inherited real upstream websocket deny. Browser auth topology ws was verified
 # separately in #626 synthetic. No live Chat app mutation, inference or WS allowed.

class StrictConnect:
 def __init__(self,paths,password):
  self.dest={ 'swrlz-engine.duckdns.org:443':paths[ENGINE], 'swrlz-chat.duckdns.org:8443':paths[CHAT], 'swrlz-login-stage.test:443':paths[LOGIN] }
  self.expected='Basic '+base64.b64encode(('stage-browser:'+password).encode()).decode();self.count=0;self.rejected=0;self.tasks=set()
 async def start(self):
  self.server=await asyncio.start_server(self.handle,'127.0.0.1',0,limit=16384);return self.server.sockets[0].getsockname()[1]
 async def stop(self):
  self.server.close();await self.server.wait_closed()
  for t in list(self.tasks):t.cancel()
  await asyncio.gather(*list(self.tasks),return_exceptions=True)
 async def handle(self,reader,writer):
  t=asyncio.current_task();self.tasks.add(t);remote=None
  try:
   raw=await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'),5);first,*lines=raw.decode('ascii').split('\r\n');parts=first.split(' ')
   if len(parts)!=3 or parts[0]!='CONNECT' or parts[1] not in self.dest:
    self.rejected+=1;writer.write(b'HTTP/1.1 403 Forbidden\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');await writer.drain();return
   auth=[x.split(':',1)[1].strip() for x in lines if ':' in x and x.split(':',1)[0].lower()=='proxy-authorization']
   if len(auth)!=1 or not hmac.compare_digest(auth[0],self.expected):
    writer.write(b'HTTP/1.1 407 Proxy Authentication Required\r\nProxy-Authenticate: Basic realm="Synthetic private stage"\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');await writer.drain();return
   # Strict mapping. No resolution, no external TCP, no proxy credential forwarding.
   upstream,remote=await asyncio.open_unix_connection(str(self.dest[parts[1]]));self.count+=1
   writer.write(b'HTTP/1.1 200 Connection Established\r\n\r\n');await writer.drain()
   async def copy(a,b):
    while True:
     data=await a.read(65536)
     if not data:break
     b.write(data);await b.drain()
   jobs=[asyncio.create_task(copy(reader,remote)),asyncio.create_task(copy(upstream,writer))]
   _,pending=await asyncio.wait(jobs,return_when=asyncio.FIRST_COMPLETED)
   for job in pending:job.cancel()
   await asyncio.gather(*jobs,return_exceptions=True)
  except (OSError,UnicodeError,asyncio.TimeoutError,asyncio.IncompleteReadError,asyncio.LimitOverrunError):pass
  finally:
   if remote:
    remote.close()
    try:await remote.wait_closed()
    except OSError:pass
   writer.close()
   try:await writer.wait_closed()
   except OSError:pass
   self.tasks.discard(t)

def cert_spki(cert):
 p=subprocess.run(['openssl','x509','-in',str(cert),'-pubkey','-noout'],capture_output=True,check=True,timeout=5)
 q=subprocess.run(['openssl','pkey','-pubin','-outform','DER'],input=p.stdout,capture_output=True,check=True,timeout=5)
 return base64.b64encode(hashlib.sha256(q.stdout).digest()).decode()

async def browser_probe(directory,static,pins,*,chromium,fixture=False):
 key,cert=pc.make_certificate(directory);password=token();proxy_password=token();store=Store(str(directory/'sessions.db'));g=BrowserGateway(directory,store,static,password=password,key=key,cert=cert,fixture=fixture);relay=None;proc=None;worker_dir=None
 try:
  await g.start();relay=StrictConnect(g.paths,proxy_password);port=await relay.start()
  cfg={'chromium':chromium,'proxy_port':port,'proxy_password':proxy_password,'spki':cert_spki(cert),'password':password,'fixture':fixture}
  worker=HERE/'browser_worker.py';child_cwd=str(HERE);env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C.UTF-8'}
  if fixture:
   cmd=['python3',str(worker)];env={**os.environ,'PYTHONPATH':''}
  else:
   pc.require(os.geteuid()==0,'BROWSER_PROBE_ROOT_REQUIRED');pw=pwd.getpwnam('debian');pc.require(pw.pw_uid!=0,'BROWSER_USER_MUST_BE_UNPRIVILEGED')
   worker_dir=Path(tempfile.mkdtemp(prefix='swrlz-private-browser-',dir='/var/tmp'));os.chown(worker_dir,0,pw.pw_gid);os.chmod(worker_dir,0o710);installed=worker_dir/'browser_worker.py';shutil.copyfile(worker,installed);os.chown(installed,0,pw.pw_gid);os.chmod(installed,0o640);home=worker_dir/'home';home.mkdir(mode=0o700);os.chown(home,pw.pw_uid,pw.pw_gid)
   child_cwd=str(home);cmd=['runuser','-u','debian','--','env','-i','PATH=/usr/sbin:/usr/bin:/sbin:/bin','LANG=C.UTF-8','HOME='+str(home),'nice','-n','10','python3',str(installed)]
  proc=await asyncio.create_subprocess_exec(*cmd,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,env=env,cwd=child_cwd,start_new_session=True)
  stdout,_=await asyncio.wait_for(proc.communicate(json.dumps(cfg).encode()),120)
  if proc.returncode!=0:
   safe=stdout.decode(errors='replace').strip();pc.require(re.fullmatch(r'CANONICAL_BROWSER_STOP: [A-Za-z0-9_]+',safe) is not None,'CANONICAL_BROWSER_WORKER_FAILED');raise pc.GateError(safe)
  result=json.loads(stdout);pc.require(all(result.get(x) is True for x in ('canonical_browser_engine_guest','canonical_chat_frame_broker','canonical_chat_app_auth_401','canonical_partitioned_embed','top_level_chat_session_absent')),'CANONICAL_BROWSER_RECEIPT_INCOMPLETE')
  pc.require(store.one('SELECT count(*) AS n FROM roots WHERE revoked=0')['n']==1,'CANONICAL_BROWSER_DUPLICATE_LOGIN');pc.require(relay.count>0,'CANONICAL_BROWSER_PROXY_NOT_USED')
  # Root revoke all synthetic sessions even though the worker already closed.
  store.run('UPDATE roots SET revoked=1');result.update({'one_synthetic_login':True,'relay_connections':relay.count,'external_or_nonallowlisted_connect_denied':relay.rejected,'live_mutations_and_websocket_denied':True,'external_google_drive_network_denied':True})
  return result
 finally:
  if proc and proc.returncode is None:
   try:os.killpg(proc.pid,signal.SIGTERM);await asyncio.wait_for(proc.wait(),5)
   except Exception:
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
  if relay:await relay.stop()
  if hasattr(g,'runners'):await g.stop()
  store.db.close()
  if worker_dir:shutil.rmtree(worker_dir,ignore_errors=True)

async def owner_main():
 pc.require(os.geteuid()==0,'RUN_WITH_SUDO');os.umask(0o077);pins=pc.pin_manifest();pc.nginx_ok();before=pc.legacy_basic_receipt();print('LIVE_BASIC_BEFORE: 3/3 HTTP 401, nginx syntax OK',flush=True)
 try:
  exe=next((p for p in ('/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/google-chrome') if os.path.isfile(p) and os.access(p,os.X_OK)),None);pc.require(bool(exe),'OWNER_CHROMIUM_NOT_INSTALLED')
  parent=Path(os.environ.get('SWRLZ_STAGE_PARENT','/var/tmp'));pc.require(parent.is_dir() and parent.resolve()==parent,'PRIVATE_PARENT_INVALID')
  if parent!=Path('/var/tmp'):pc.require(parent.stat().st_uid==0 and parent.stat().st_mode&0o077==0,'PRIVATE_PARENT_NOT_ROOT_OWNED')
  with tempfile.TemporaryDirectory(prefix='swrlz-private-browser-auth-',dir=parent) as tmp:
   d=Path(tmp);os.chmod(d,0o700);static=pc.snapshot(pc.ENGINE_ROOT,d/'engine',pins);print('SEALED_ENGINE_SNAPSHOT: 11/11 SHA256+size PASS',flush=True)
   result=await browser_probe(d,static,pins,chromium=exe,fixture=False)
  print('PRIVATE_BROWSER_STAGE_CLEANED',flush=True)
 finally:
  pc.nginx_ok();pc.require(before==pc.legacy_basic_receipt(),'LIVE_BASIC_CHANGED_DURING_BROWSER_TEST');print('LIVE_BASIC_AFTER: 3/3 HTTP 401 unchanged, nginx syntax OK',flush=True)
 print('PRIVATE_CANONICAL_BROWSER_PASS '+json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
 try:asyncio.run(owner_main())
 except pc.GateError as e:print('PRIVATE_CANONICAL_BROWSER_STOP: '+str(e));raise SystemExit(1)
 except Exception as e:print('PRIVATE_CANONICAL_BROWSER_STOP: '+type(e).__name__+' (no sensitive exception details)');raise SystemExit(1)
