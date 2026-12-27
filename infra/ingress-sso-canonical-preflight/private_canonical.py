"""Transient ROOT-ONLY canonical ingress preflight. No public or TCP listener.

Not an installation, replacement, or cutover. All service routes are read-only
and exact allowlists. The live Chat backend is never sent a mutation/WS request.
"""
from __future__ import annotations
import asyncio, hashlib, html, json, os, re, ssl, stat, subprocess, tempfile
from pathlib import Path
from urllib.parse import urlsplit
from aiohttp import ClientSession, ClientTimeout, CookieJar, DummyCookieJar, UnixConnector, web
from yarl import URL
from gateway import Gateway, Store, APP, ROOT, ATTEMPT, CSRF, EMBED, deny, fail_closed, token, canonical_host

ENGINE='https://swrlz-engine.duckdns.org'; CHAT='https://swrlz-chat.duckdns.org:8443'; LOGIN='https://swrlz-login-stage.test'
CHAT_UPSTREAM='http://127.0.0.1:8766'; ENGINE_ROOT=Path('/var/www/swrlz-engine')
HERE=Path(__file__).resolve().parent
PIN_SHA='1547f1e14e816793a314d2e0c058960bdf64d0d5f948072aba16966bf9344da7'
GATEWAY_SHA='1192dd7641905a11e03f4f46c7da5bca66564168bd5218f564e8342832c48604'
CHAT_GET={'/','/forge/embed-client.js','/forge/login','/api/account/status','/api/account/me'}
NAV={'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document','Accept-Encoding':'identity'}
COOKIE_NAMES={APP,ROOT,ATTEMPT,CSRF,EMBED,'__Host-stage-login'}

class GateError(Exception):pass

def require(ok,label):
 if not ok:raise GateError(label)
def sha(data):return hashlib.sha256(data).hexdigest()
async def read_bounded(stream,limit):
 chunks=[];size=0
 async for chunk in stream.iter_chunked(65536):
  size+=len(chunk);require(size<=limit,'PRIVATE_RESPONSE_LIMIT');chunks.append(chunk)
 return b''.join(chunks)
def pin_manifest():
 p=HERE/'engine-pins.json'; b=p.read_bytes(); require(sha(b)==PIN_SHA,'ENGINE_PIN_MANIFEST_MISMATCH');require(sha((HERE/'gateway.py').read_bytes())==GATEWAY_SHA,'GATEWAY_SOURCE_MISMATCH');x=json.loads(b);require(x['target']==str(ENGINE_ROOT) and len(x['assets'])==11,'ENGINE_PIN_TARGET_MISMATCH');return x['assets']

def snapshot(root:Path,dest:Path,pins):
 # Root and each parent must resolve to the declared directory; never follow symlinks.
 require(root.resolve()==root and root.is_dir(),'ENGINE_DOCROOT_MISSING_OR_ALIAS');dest.mkdir(mode=0o700)
 out={}
 for rel,meta in pins.items():
  require(re.fullmatch(r'[A-Za-z0-9_./-]+',rel) and not any(p in ('','..','.') for p in rel.split('/')),'UNSAFE_ASSET_PIN')
  candidate=root/rel;require(candidate.resolve()==candidate,'ENGINE_ASSET_SYMLINK_REFUSED')
  fd=os.open(candidate,os.O_RDONLY|os.O_NOFOLLOW)
  try:
   st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and st.st_size==meta['bytes'],'ENGINE_ASSET_SIZE_MISMATCH')
   with os.fdopen(fd,'rb',closefd=False) as f:b=f.read(meta['bytes']+1)
   require(len(b)==meta['bytes'] and sha(b)==meta['sha256'],'ENGINE_ASSET_SHA_MISMATCH')
  finally:os.close(fd)
  target=dest/rel;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);target.write_bytes(b);os.chmod(target,0o600);out['/'+rel]=target
 out['/']=out['/index.html'];return out

def make_certificate(directory):
 key=directory/'tls.key';cert=directory/'tls.crt';
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=swrlz-login-stage.test','-addext','subjectAltName=DNS:swrlz-engine.duckdns.org,DNS:swrlz-chat.duckdns.org,DNS:swrlz-login-stage.test','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
 os.chmod(key,0o600);os.chmod(cert,0o600);return key,cert

class PrivateCanonicalGateway(Gateway):
 def __init__(self,directory,store,static,*,password,key,cert,fixture=False):
  # The reviewed gateway rejects canonical origins. Initialize its validation against
  # reserved staging placeholders, then bind ONLY these hard-coded canonical names
  # through the private Unix-only adapter below. No user-configurable origin/listener.
  require(directory.stat().st_uid==os.getuid() and not directory.stat().st_mode&0o077,'PRIVATE_DIRECTORY_REQUIRED')
  require(fixture or os.geteuid()==0,'ROOT_ONLY_CANONICAL_PREFLIGHT')
  salt=os.urandom(24);config={'staging_only':True,'username':'stage-probe','password_hash':hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000).hex(),'password_salt':salt.hex(),'password_rounds':600000,'login_origin':'https://login.test:18445','apps':{'engine':{'origin':'https://engine.test:18443','upstream':'http://127.0.0.1:18446','exchange_secret':token()},'chat':{'origin':'https://chat.test:18444','upstream':CHAT_UPSTREAM,'exchange_secret':token()}},'private_socket':str(directory/'exchange.sock'),'cert':str(cert),'key':str(key),'ttl':{'root':120,'app':90,'attempt':45,'code':15,'login':30}}
  super().__init__(config,store)
  self.login_origin=LOGIN;self.apps['engine']['origin']=ENGINE;self.apps['chat']['origin']=CHAT
  self.paths={ENGINE:directory/'engine.sock',CHAT:directory/'chat.sock',LOGIN:directory/'login.sock'}
  self.static=static;self.fixture=fixture;self.directory=directory
  # Real canonical preflight intentionally does not enable experimental embed or any
  # write/WS route. Previous stage proved those against synthetic upstreams only.
  self.embed_pairs={}
 async def start(self):
  await self.init();self.runners=[];self.cleanup_task=asyncio.create_task(self.periodic_cleanup());os.umask(0o077)
  sslctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);sslctx.minimum_version=ssl.TLSVersion.TLSv1_2;sslctx.load_cert_chain(self.config['cert'],self.config['key'])
  async def serve(path,handler,tls):
   require(not path.exists(),'PRIVATE_SOCKET_ALREADY_EXISTS')
   a=web.Application(client_max_size=16384,middlewares=[fail_closed]);a.router.add_route('*','/{tail:.*}',handler);r=web.AppRunner(a,access_log=None,shutdown_timeout=2);await r.setup();self.runners.append(r)
   await web.UnixSite(r,str(path),ssl_context=tls).start();os.chmod(path,0o600);st=path.stat();require(stat.S_ISSOCK(st.st_mode) and st.st_uid==os.getuid() and st.st_mode&0o077==0,'PRIVATE_SOCKET_MODE')
  async def exchange_only(req):return await self.exchange(req) if req.path=='/exchange' else deny(404)
  await serve(Path(self.private_socket),exchange_only,None)
  await serve(self.paths[LOGIN],self.login,sslctx)
  for app,item in self.apps.items():
   async def handler(req,app=app):return await self.app(req,app)
   await serve(self.paths[item['origin']],handler,sslctx)
 async def stop(self):
  await super().stop()
  for path in self.paths.values():path.unlink(missing_ok=True)
 def request_headers(self,req):
  h=super().request_headers(req)
  # Fixed trusted values, never forwarded client-supplied host/identity. Existing
  # canonical app Origin, dedicated app cookie, and bearer/custom headers remain.
  h['Host']=canonical_host(CHAT);h['X-Forwarded-Host']=canonical_host(CHAT);h['X-Forwarded-Proto']='https';h['X-Forwarded-Port']='8443'
  return h
 async def proxy(self,req,app,raw,embedded=None):
  if embedded or req.method not in ('GET','HEAD'):return deny(403)
  if app=='engine':
   if req.path not in self.static or req.query:return deny(404)
   if not self.store.active(raw,app):return deny(401)
   path=self.static[req.path]
   # FileResponse retains MIME, ETag and byte-range semantics for pinned files.
   # No unpinned path is served. Snapshot is private and immutable during preflight.
   r=web.FileResponse(path,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
   return r
  if app!='chat' or req.path not in CHAT_GET:return deny(404)
  if req.query and not (req.path=='/' and dict(req.query)=={'forgeEmbed':'1'}):return deny(403)
  return await super().proxy(req,app,raw,embedded=None)
 async def websocket(self,req,app,raw,embedded=False):
  # A real live Chat websocket can create a durable/inference conversation. Never
  # initiate one in a read-only owner probe. Actual canonical upgrade testing is a
  # separate staged backend operation, fixture-only route tests remain in #626.
  return deny(403)

class TLSUnixConnector(UnixConnector):
 # aiohttp 3.14.5's standard UnixConnector does NOT pass TLS parameters to
 # create_unix_connection; use an explicit verified SSL context and canonical SNI.
 # Pinned dependency and independent CI cover this version-specific adapter.
 def __init__(self,path,context,host):
  super().__init__(path=str(path));self.verified_context=context;self.verified_host=host
 async def _create_connection(self,req,traces,timeout):
  require(req.is_ssl() and req.url.host==self.verified_host,'PRIVATE_TLS_ORIGIN_MISMATCH')
  _,proto=await asyncio.wait_for(self._loop.create_unix_connection(self._factory,self._path,ssl=self.verified_context,server_hostname=self.verified_host),timeout=timeout.sock_connect or 10)
  return proto

class PrivateClient:
 def __init__(self,paths,cert):
  self.paths=paths;self.jar=CookieJar();self.sessions={};self.context=ssl.create_default_context(cafile=str(cert));self.context.minimum_version=ssl.TLSVersion.TLSv1_2
 async def start(self):
  for origin,path in self.paths.items():self.sessions[origin]=ClientSession(connector=TLSUnixConnector(path,self.context,urlsplit(origin).hostname),cookie_jar=self.jar,trust_env=False,timeout=ClientTimeout(total=10))
 async def close(self):
  for session in self.sessions.values():await session.close()
 async def request(self,url,method='GET',headers=None,data=None):
  u=URL(url);origin=str(u.origin());require(origin in self.sessions,'PRIVATE_REDIRECT_ORIGIN_REFUSED')
  async with self.sessions[origin].request(method,u,headers=headers or {},data=data,ssl=self.context,allow_redirects=False) as r:
   b=await read_bounded(r.content,16_000_000);return r.status,b,dict(r.headers),r.headers.get('Location')
 async def follow(self,url,headers=None):
  for _ in range(8):
   res=await self.request(url,headers=headers)
   if res[0] not in (301,302,303,307,308):return url,res
   require(bool(res[3]),'PRIVATE_REDIRECT_MISSING');url=str(URL(url).join(URL(res[3])))
  raise GateError('PRIVATE_REDIRECT_LIMIT')
 async def authenticate(self,password):
  url,res=await self.follow(ENGINE+'/',NAV);require(url.startswith(LOGIN+'/') and res[0]==200 and b'Staging server sign in' in res[1],'EXPECTED_PRIVATE_LOGIN_FORM')
  match=re.search(rb'name="csrf" value="([A-Za-z0-9_-]{43})"',res[1]);require(bool(match),'LOGIN_CSRF_MISSING')
  status,body,_,_=await self.request(LOGIN+'/_sso/login','POST',{'Origin':LOGIN},{'username':'stage-probe','password':password,'csrf':match.group(1).decode()});require(status==200 and b'Server sign in complete' in body,'PRIVATE_LOGIN_REJECTED')
  nxt=re.search(rb'href="([^"]+)"',body);require(bool(nxt),'PRIVATE_CONTINUE_MISSING');url,res=await self.follow(html.unescape(nxt.group(1).decode()),NAV);require(url==ENGINE+'/' and res[0]==200,'PRIVATE_ENGINE_HANDOFF_FAILED')
  return res[1]

async def upstream_get(path):
 # No actual existing app cookie/token is supplied. Never print body or client ID.
 headers={'Host':canonical_host(CHAT),'X-Forwarded-Host':canonical_host(CHAT),'X-Forwarded-Proto':'https','X-Forwarded-Port':'8443','Accept-Encoding':'identity'}
 async with ClientSession(cookie_jar=DummyCookieJar(),timeout=ClientTimeout(total=10),trust_env=False) as client:
  async with client.get(CHAT_UPSTREAM+path,headers=headers,allow_redirects=False) as r:
   body=await read_bounded(r.content,2_000_000);return r.status,body

def account_status(body):
 data=json.loads(body);return bool(data.get('durable')),bool(data.get('googleClientId')),data.get('authority')=='encrypted-postgres-google-account-chat'

async def verify_private(directory,static,pins,fixture=False):
 key,cert=make_certificate(directory);password=token();store=Store(str(directory/'sessions.db'));g=PrivateCanonicalGateway(directory,store,static,password=password,key=key,cert=cert,fixture=fixture);client=None
 try:
  # Direct canonical read-only probes; app-layer auth must be present without ingress.
  baseline={p:await upstream_get(p) for p in sorted(CHAT_GET)}
  require(baseline['/'][0]==200 and b'/forge/embed-client.js' in baseline['/'][1],'CHAT_CANONICAL_ROOT_INCOMPATIBLE')
  require(baseline['/forge/embed-client.js'][0]==200 and len(baseline['/forge/embed-client.js'][1])>500,'CHAT_CANONICAL_BROKER_MISSING')
  require(baseline['/forge/login'][0]==200,'CHAT_CANONICAL_LOGIN_MISSING')
  require(baseline['/api/account/status'][0]==200 and all(account_status(baseline['/api/account/status'][1])),'CHAT_GOOGLE_AUTHORITY_NOT_READY')
  require(baseline['/api/account/me'][0]==401,'CHAT_APPLICATION_AUTH_UNEXPECTED')
  await g.start();client=PrivateClient(g.paths,cert);await client.start()
  for origin,path in ((ENGINE,'/index.html'),(CHAT,'/'),(CHAT,'/api/account/status')):
   require((await client.request(origin+path))[0]==401,'PRIVATE_INGRESS_UNAUTH_BYPASS')
  body=await client.authenticate(password);require(sha(body)==pins['index.html']['sha256'],'PRIVATE_ENGINE_INDEX_BYTES_MISMATCH')
  for rel,meta in pins.items():
   res=await client.request(ENGINE+'/'+rel,headers={'Accept-Encoding':'identity'});require(res[0]==200 and sha(res[1])==meta['sha256'],'PRIVATE_ENGINE_ASSET_BYTES_MISMATCH')
  require((await client.request(ENGINE+'/.env'))[0]==404,'PRIVATE_ENGINE_UNPINNED_PATH_EXPOSED')
  # top-level Chat same exact canonical origin, one shared synthetic identity.
  url,res=await client.follow(CHAT+'/',NAV);require(url==CHAT+'/' and res[0]==200 and sha(res[1])==sha(baseline['/'][1]),'PRIVATE_CHAT_ROOT_BYTES_MISMATCH')
  for p,(status,direct) in baseline.items():
   actual=await client.request(CHAT+p,headers={'Accept-Encoding':'identity'});require(actual[0]==status,'PRIVATE_CHAT_STATUS_MISMATCH')
   if p in ('/','/forge/embed-client.js','/forge/login'):require(sha(actual[1])==sha(direct),'PRIVATE_CHAT_STATIC_BYTES_MISMATCH')
   if p=='/api/account/status':require(account_status(actual[1])==account_status(direct),'PRIVATE_CHAT_ACCOUNT_AUTHORITY_MISMATCH')
  req=await client.request(CHAT+'/api/account/google','POST',{'Origin':CHAT},{'fixture':'never-forwarded'});require(req[0] in (403,404),'PRIVATE_CHAT_MUTATION_NOT_REFUSED')
  require((await client.request(CHAT+'/api/chat'))[0]==404,'PRIVATE_CHAT_UNAPPROVED_ROUTE_EXPOSED')
  require((await client.request(CHAT+'/ws',headers={'Origin':CHAT,'Upgrade':'websocket','Connection':'Upgrade'}))[0]==403,'PRIVATE_CHAT_WS_MUST_BE_HELD')
  ec=client.jar.filter_cookies(URL(ENGINE));cc=client.jar.filter_cookies(URL(CHAT));gc=client.jar.filter_cookies(URL(LOGIN))
  require(APP in ec and APP in cc and ROOT not in ec and ROOT not in cc and ROOT in gc and APP not in gc and ec[APP].value!=cc[APP].value,'PRIVATE_HOST_COOKIE_ISOLATION')
  require(store.one('SELECT count(*) AS n FROM roots WHERE revoked=0')['n']==1,'PRIVATE_DUPLICATE_LOGIN')
  status,body,_,_=await client.request(LOGIN+'/_sso/logout');match=re.search(rb'name="csrf" value="([A-Za-z0-9_-]{43})"',body);require(status==200 and bool(match),'PRIVATE_LOGOUT_FORM_MISSING')
  require((await client.request(LOGIN+'/_sso/logout','POST',{'Origin':LOGIN},{'csrf':match.group(1).decode()}))[0]==200,'PRIVATE_LOGOUT_FAILED')
  require((await client.request(ENGINE+'/index.html'))[0]==401 and (await client.request(CHAT+'/'))[0]==401,'PRIVATE_GLOBAL_REVOCATION_FAILED')
  return {'engine_assets':len(pins),'chat_read_only_routes':len(baseline),'one_synthetic_login':True,'canonical_tls_verified':True,'application_auth_401_preserved':True,'mutations_and_live_websocket_denied':True,'root_cookie_scope_isolated':True,'global_revocation':True}
 finally:
  if client:await client.close()
  if hasattr(g,'runners'):await g.stop()
  store.db.close()

def legacy_basic_receipt():
 results=[]
 for origin,path,host,port in ((ENGINE,'/','swrlz-engine.duckdns.org',443),(CHAT,'/','swrlz-chat.duckdns.org',8443),(CHAT,'/forge/login','swrlz-chat.duckdns.org',8443)):
  # Exact trusted canonical TLS names; resolve only to this server's Nginx.
  r=subprocess.run(['curl','--noproxy','*','--resolve',f'{host}:{port}:127.0.0.1','--max-time','10','-sS','-D','-','-o','/dev/null',origin+path],capture_output=True,timeout=15)
  require(r.returncode==0,'LIVE_BASIC_TLS_PROBE_FAILED');lines=r.stdout.splitlines();require(any(re.match(rb'HTTP/[^ ]+ 401(?: |$)',x) for x in lines) and any(re.match(rb'(?i)^www-authenticate:\s*basic(?: |$)',x) for x in lines),'LIVE_BASIC_CHALLENGE_MISSING')
  results.append({'origin':origin,'path':path,'status':401,'basic':True})
 return results

def nginx_ok():
 r=subprocess.run(['nginx','-t'],capture_output=True,timeout=15);require(r.returncode==0,'LIVE_NGINX_CONFIG_TEST_FAILED')

async def owner_main():
 require(os.geteuid()==0,'RUN_WITH_SUDO_FOR_ROOT_ONLY_TEMP_SOCKETS');os.umask(0o077);pins=pin_manifest();nginx_ok();before=legacy_basic_receipt();print('LIVE_BASIC_BEFORE: 3/3 HTTP 401, nginx syntax OK',flush=True)
 result=None
 try:
  parent=Path(os.environ.get('SWRLZ_STAGE_PARENT','/var/tmp'));require(parent.is_dir() and parent.resolve()==parent,'PRIVATE_PARENT_INVALID')
  if parent!=Path('/var/tmp'):require(parent.stat().st_uid==0 and parent.stat().st_mode&0o077==0,'PRIVATE_PARENT_NOT_ROOT_OWNED')
  with tempfile.TemporaryDirectory(prefix='swrlz-private-auth-',dir=parent) as tmp:
   directory=Path(tmp);os.chmod(directory,0o700);static=snapshot(ENGINE_ROOT,directory/'engine',pins);print('SEALED_ENGINE_SNAPSHOT: 11/11 SHA256+size PASS',flush=True)
   result=await verify_private(directory,static,pins,fixture=False)
  print('PRIVATE_STAGE_CLEANED: temporary sockets, key and synthetic DB removed',flush=True)
 finally:
  nginx_ok();after=legacy_basic_receipt();require(before==after,'LIVE_BASIC_CHANGED_DURING_TEST');print('LIVE_BASIC_AFTER: 3/3 HTTP 401 unchanged, nginx syntax OK',flush=True)
 if result:print('PRIVATE_CANONICAL_PREFLIGHT_PASS '+json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
 try:asyncio.run(owner_main())
 except GateError as e:print('PRIVATE_CANONICAL_PREFLIGHT_STOP: '+str(e));raise SystemExit(1)
 except Exception as e:print('PRIVATE_CANONICAL_PREFLIGHT_STOP: '+type(e).__name__+' (no sensitive exception details)');raise SystemExit(1)
