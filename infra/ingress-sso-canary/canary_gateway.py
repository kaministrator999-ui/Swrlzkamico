"""Opt-in production canary candidate. No live installation or Nginx edit here.

Nginx terminates trusted TLS and authenticates the dedicated login verifier using
its existing auth_basic provider. This service never sees the Basic password or
htpasswd file. All public-facing backend sockets are permissioned Unix sockets.
"""
from __future__ import annotations
import argparse,asyncio,html,json,os,re,signal,stat
from pathlib import Path
from urllib.parse import urlencode,urlsplit,unquote,parse_qsl
from aiohttp import ClientSession,ClientTimeout,DummyCookieJar,UnixConnector,web
from protocol_core import Gateway,Store,ROOT,ATTEMPT,APP,LOGIN,CSRF,EMBED,MODE,EMODE,INTERNAL_COOKIES,token,digest,equal,response,redirect,deny,setcookie,clearcookie,canonical_host,fail_closed,SAFE_METHODS

ENGINE='https://swrlz-engine.duckdns.org';CHAT='https://swrlz-chat.duckdns.org:8443';LOGIN_ORIGIN='https://swrlz-login.duckdns.org'
STATIC_EXT={'.html','.js','.mjs','.json','.css','.png','.jpg','.jpeg','.webp','.svg','.ico','.wasm','.glb','.gltf','.bin','.txt','.md','.woff','.woff2','.zip','.ktx2','.dds','.tga','.obj','.mtl','.fbx','.wav','.mp3','.ogg','.mp4','.webm'}
SENSITIVE={'code','state','token','access_token','refresh_token','id_token','credential','password','authorization','session','secret','key'}
HDR_PROTO='X-Swrlz-Ingress-Proto';HDR_ROUTE='X-Swrlz-Ingress-Route';HDR_USER='X-Swrlz-Ingress-Verified-User';HDR_TRUST='X-Swrlz-Ingress-Trust'

def require(ok,label):
 if not ok:raise ValueError(label)
def local_return(path):
 if not isinstance(path,str) or len(path)>2048 or not path.startswith('/') or path.startswith('//') or '\\' in path or any(ord(c)<32 or ord(c)==127 for c in path):return False
 try:
  u=urlsplit(path);decoded=unquote(u.path)
  if u.scheme or u.netloc or u.fragment or decoded.startswith('//') or '\\' in decoded or any(ord(c)<32 for c in decoded) or any(x in ('.','..') for x in decoded.split('/')) or decoded.startswith('/_sso') or any(k.lower() in SENSITIVE for k,_ in parse_qsl(u.query,keep_blank_values=True)):return False
  return True
 except ValueError:return False

def js(v):return json.dumps(v,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def partition(r,name,value,age):r.headers.add('Set-Cookie',f'{name}={value}; Secure; HttpOnly; SameSite=None; Partitioned; Path=/; Max-Age={age}')
def audit(event):print('SWRLZ_CANARY_'+event,flush=True)
def no_store_json(payload,status=200):return web.json_response(payload,status=status,headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'})
def first_party_continue(url):
 u=html.escape(url,quote=True);return response('<!doctype html><title>Server sign in complete</title><meta http-equiv="refresh" content="0;url='+u+'"><p>Signed in. <a href="'+u+'">Continue</a></p>')

class CanaryGateway(Gateway):
 def __init__(self,config,store,*,fixture=False):
  self.config=config;self.store=store;self.fixture=fixture;self.apps=config['apps'];self.login_origin=config['login_origin'];self.owner=config['owner_username'];self.nginx_trust=config['nginx_trust'];self.read_timeout=int(config.get('upstream_read_timeout',3600));self.ttl=config.get('ttl',{'root':28800,'app':28800,'attempt':180,'code':30,'login':120,'mode':2592000})
  require(re.fullmatch(r'[A-Za-z0-9_-]{43}',self.nginx_trust) and 30<=self.read_timeout<=86400,'private Nginx trust token and reviewed upstream timeout required')
  require(re.fullmatch(r'[A-Za-z0-9_.@-]{1,128}',self.owner),'owner username must be explicitly configured')
  require(set(self.apps)=={'engine','chat'},'exactly two named apps in canary')
  require(config.get('mode')==('fixture' if fixture else 'opt-in-canary'),'mode mismatch')
  if not fixture:
   require(os.geteuid()!=0,'run as dedicated non-root service user')
   require(config['login_origin']==LOGIN_ORIGIN and self.apps['engine']['origin']==ENGINE and self.apps['chat']['origin']==CHAT and self.apps['chat']['upstream']=='http://127.0.0.1:8766','canonical host/port/upstream must match reviewed topology')
   require(config['engine_docroot']=='/var/www/swrlz-engine','canonical Engine document root only')
  else:
   require(all(urlsplit(o).scheme=='https' and (urlsplit(o).hostname.endswith('.test') or urlsplit(o).hostname in ('127.0.0.1','127.0.0.2','127.0.0.3')) for o in [self.login_origin]+[x['origin'] for x in self.apps.values()]),'fixture uses reserved test names')
  require(len({urlsplit(o).hostname for o in [self.login_origin]+[x['origin'] for x in self.apps.values()]})==3,'distinct origin hosts required')
  for key in ('root','app','attempt','code','login','mode'):require(isinstance(self.ttl[key],int) and 1<=self.ttl[key]<=(2592000 if key=='mode' else 28800),'invalid TTL')
  require(self.ttl['code']<=60 and self.ttl['attempt']<=300 and self.ttl['login']<=300 and self.ttl['app']<=self.ttl['root'] and self.ttl['mode']>=self.ttl['root'],'TTL bounds invalid')
  self.state_dir=Path(config['state_dir']);self.socket_dir=Path(config['socket_dir']);self.docroot=Path(config['engine_docroot'])
  require(self.state_dir.stat().st_uid==os.getuid() and self.state_dir.stat().st_mode&0o077==0,'private state directory ownership/mode')
  require(self.socket_dir.resolve()==self.socket_dir and self.socket_dir.stat().st_uid==os.getuid() and self.socket_dir.stat().st_mode&0o027==0,'socket directory must be service-owned and not world/group writable')
  require(self.docroot.resolve()==self.docroot and self.docroot.is_dir(),'Engine document root must be real directory')
  if not fixture:require(not os.access(self.docroot,os.W_OK),'service must not write Engine docroot')
  self.private_socket=str(self.state_dir/'exchange.sock');self.private_tcp_port=None;self.paths={'engine':self.socket_dir/'engine.sock','chat':self.socket_dir/'chat.sock','login':self.socket_dir/'login.sock'}
  for x in self.apps.values():x['exchange_secret']=token()
  self.http=None;self.private=None;self.sockets=set();self.embed_pairs={'engine':'chat'}
  saved=self.store.one('SELECT value FROM meta WHERE key=?','owner_subject');require(not saved or saved['value']==self.owner,'owner identity changed; administrator must rotate session database')
  self.store.run('INSERT OR IGNORE INTO meta VALUES(?,?)','owner_subject',self.owner)
 def host_ok(self,req,origin):
  route='login' if origin==self.login_origin else next((k for k,v in self.apps.items() if v['origin']==origin),'')
  return req.host.lower()==canonical_host(origin) and equal(req.headers.get(HDR_PROTO),'https') and equal(req.headers.get(HDR_ROUTE),route) and equal(req.headers.get(HDR_TRUST),self.nginx_trust)
 async def init(self):
  # Preserve long-running application streams; no blanket 30s fixture timeout.
  # Root/session checks still interrupt the connection on explicit revoke/expiry.
  self.http=ClientSession(timeout=ClientTimeout(total=None,connect=10,sock_connect=10,sock_read=self.read_timeout),auto_decompress=False,trust_env=False,raise_for_status=False,cookie_jar=DummyCookieJar())
  self.private_base='http://localhost';self.private=ClientSession(connector=UnixConnector(path=self.private_socket),timeout=ClientTimeout(total=3),trust_env=False,cookie_jar=DummyCookieJar())
 def auth_start(self,req,app,path):
  if not local_return(path):return deny(400)
  state=token();self.store.run('INSERT INTO attempts VALUES(?,?,?,?)',digest(state),app,path,self.store.clock()+self.ttl['attempt']);out=redirect(self.auth_url(app,state));setcookie(out,ATTEMPT,state,self.ttl['attempt']);return out
 async def login(self,req):
  if not self.host_ok(req,self.login_origin):return deny()
  if req.path!='/_sso/verify' and req.headers.get(HDR_USER):return deny()
  if req.path=='/_sso/authorize' and req.method=='GET':
   app=req.query.get('client');state=req.query.get('state');cb=req.query.get('redirect_uri')
   if app not in self.apps or cb!=self.apps[app]['origin']+'/_sso/callback' or not self.store.attempt(state,app):return deny()
   root=self.store.root(req.cookies.get(ROOT))
   if root:
    code=token();self.store.run('INSERT INTO codes VALUES(?,?,?,?,?)',digest(code),app,digest(state),root['id'],self.store.clock()+self.ttl['code']);return redirect(cb+'?'+urlencode({'code':code,'state':state}))
   challenge,csrf=token(),token();self.store.run('INSERT INTO challenges VALUES(?,?,?,?)',digest(challenge),state,digest(csrf),self.store.clock()+self.ttl['login']);r=response('<!doctype html><meta name="viewport" content="width=device-width"><title>Server sign in</title><h1>Sign in to §wyrlz server</h1><p>Your browser will request the existing server username/password once. This is separate from Google.</p><form method="post" action="/_sso/verify"><input type="hidden" name="csrf" value="'+csrf+'"><button>Sign in to server</button></form>');r.headers['Referrer-Policy']='strict-origin';setcookie(r,LOGIN,challenge,self.ttl['login']);return r
  if req.path=='/_sso/verify' and req.method=='POST':
   # Native Nginx auth_basic has already verified the exact configured owner. No
   # raw Authorization/Basic credential or htpasswd hash reaches this process.
   if req.headers.get('Authorization') or not equal(req.headers.get(HDR_USER),self.owner) or not self.same_origin(req,self.login_origin) or req.content_type!='application/x-www-form-urlencoded':return deny()
   data=await req.post();ch=req.cookies.get(LOGIN);c=self.store.one('SELECT * FROM challenges WHERE id=? AND expires>?',digest(ch),self.store.clock())
   if not c or not equal(digest(data.get('csrf')),c['csrf']):return deny()
   a=self.store.one('SELECT * FROM attempts WHERE id=? AND expires>?',digest(c['state']),self.store.clock())
   if not a or not local_return(a['next']):return deny()
   self.store.db.execute('BEGIN IMMEDIATE')
   try:
    if self.store.run('DELETE FROM challenges WHERE id=? AND expires>?',digest(ch),self.store.clock()).rowcount!=1:self.store.db.rollback();return deny()
    old=self.store.root(req.cookies.get(ROOT))
    if old:self.store.run('UPDATE roots SET revoked=1 WHERE id=?',old['id'])
    raw,csrf=token(),token();self.store.run('INSERT INTO roots VALUES(?,?,?,0)',digest(raw),self.store.clock()+self.ttl['root'],digest(csrf));self.store.db.commit()
   except Exception:self.store.db.rollback();raise
   audit('ROOT_LOGIN_VERIFIED');out=first_party_continue(self.auth_url(a['app'],c['state']));setcookie(out,ROOT,raw,self.ttl['root']);setcookie(out,CSRF,csrf,self.ttl['root']);clearcookie(out,LOGIN);return out
  if req.path=='/_sso/logout' and req.method=='GET':
   root=self.store.root(req.cookies.get(ROOT));csrf=req.cookies.get(CSRF)
   if not root or not equal(digest(csrf),root['csrf']):return response('No active server login. Your browser may retain its saved Basic credential.')
   r=response('<!doctype html><title>Server sign out</title><form method="post" action="/_sso/logout"><input type="hidden" name="csrf" value="'+html.escape(csrf)+'"><button>Sign out all server pages</button></form>');r.headers['Referrer-Policy']='strict-origin';return r
  if req.path=='/_sso/logout' and req.method=='POST':
   if not self.same_origin(req,self.login_origin) or req.content_type!='application/x-www-form-urlencoded':return deny()
   root=self.store.root(req.cookies.get(ROOT));csrf=(await req.post()).get('csrf')
   if not root or not equal(csrf,req.cookies.get(CSRF)) or not equal(digest(csrf),root['csrf']):return deny()
   self.store.run('UPDATE roots SET revoked=1 WHERE id=?',root['id']);audit('ROOT_REVOKED');r=response('Signed out of server sessions. Your browser may retain its saved Basic credential; sign in again only when you choose.');clearcookie(r,ROOT);clearcookie(r,CSRF);return r
  return deny(404)
 async def callback(self,req,app):
  origin=self.apps[app]['origin'];state=req.query.get('state');code=req.query.get('code')
  if not equal(state,req.cookies.get(ATTEMPT)) or not self.store.attempt(state,app) or not digest(code):return deny()
  try:
   async with self.private.post(self.private_base+'/exchange',json={'client':app,'state':state,'code':code,'redirect_uri':origin+'/_sso/callback'},headers={'Authorization':'Bearer '+self.apps[app]['exchange_secret']}) as src:
    if src.status!=200:return deny()
    result=await src.json()
  except Exception:return deny(503)
  nxt=result.get('next');raw=result.get('session');session=self.store.active(raw,app)
  if not local_return(nxt) or not session:return deny()
  if app=='engine':out=self.bootstrap(session,nxt)
  else:out=first_party_continue(origin+nxt)
  setcookie(out,APP,raw,self.ttl['app']);setcookie(out,MODE,'1',self.ttl['mode']);clearcookie(out,ATTEMPT);return out
 def bootstrap(self,session,nxt):
  source,target=self.apps['engine']['origin'],self.apps['chat']['origin'];grant,nonce,scriptnonce=token(),token(),token();now=self.store.clock();until=now+self.ttl['code']
  self.store.db.execute('BEGIN IMMEDIATE')
  try:
   self.store.run('INSERT INTO embed_grants VALUES(?,?,?,?,?,?)',digest(grant),'engine','chat',session['id'],session['root'],until)
   self.store.run('INSERT INTO bootstrap VALUES(?,?,?,?,?,?,?,0,0)',digest(nonce),digest(grant),session['root'],session['id'],nxt,None,until);self.store.db.commit()
  except Exception:self.store.db.rollback();raise
  # Actual production transition: wait until authenticated child cookie verification,
  # not merely a successful Set-Cookie header or a timer, before entering Engine.
  body='<!doctype html><meta name="viewport" content="width=device-width"><title>Connecting §C</title><h1>Connecting embedded Chat</h1><p id="status">Checking your browser’s isolated Chat session…</p><iframe name="sso-chat-bootstrap" id="bridge" title="Secure Chat connection" hidden></iframe><form id="grant" method="post" action="'+target+'/_sso/embed-accept" target="sso-chat-bootstrap"><input type="hidden" name="grant" value="'+grant+'"><input type="hidden" name="nonce" value="'+nonce+'"></form><section id="fallback" hidden><p>This browser did not confirm its isolated embedded session. No authentication protection has been disabled.</p><p><a href="'+target+'/_sso/start" target="_blank" rel="noopener noreferrer">Open Chat separately using the same server sign-in</a></p><form method="post" action="/_sso/legacy"><input type="hidden" name="return" value="'+html.escape(nxt,quote=True)+'"><button>Return to existing Basic Auth mode</button></form></section><script nonce="'+scriptnonce+'">const f=document.getElementById("bridge"),n='+js(nonce)+',o='+js(target)+',p='+js(target+'/_sso/partition-check?'+urlencode({'nonce':nonce}))+';let done=false;const t=setTimeout(()=>{if(done)return;done=true;document.getElementById("status").textContent="Embedded connection unavailable";document.getElementById("fallback").hidden=false},15000);window.addEventListener("message",e=>{if(done||e.origin!==o||e.source!==f.contentWindow||e.data?.type!=="swrlz-sso-embed-ready"||e.data?.nonce!==n)return;done=true;clearTimeout(t);location.replace(p)});document.getElementById("grant").submit();</script>'
  r=response(body);r.headers['Referrer-Policy']='strict-origin';r.headers['Content-Security-Policy']="default-src 'none'; script-src 'nonce-"+scriptnonce+"'; form-action 'self' "+target+"; frame-src "+target+"; frame-ancestors 'none'; base-uri 'none'";return r
 async def embed_accept(self,req):
  source=self.apps['engine']['origin'];target=self.apps['chat']['origin']
  if req.method!='POST' or req.content_type!='application/x-www-form-urlencoded' or req.headers.get('Sec-Fetch-Dest')!='iframe' or not self.same_origin(req,source):return deny()
  form=await req.post();grant=form.get('grant');nonce=form.get('nonce');b=self.store.one('SELECT * FROM bootstrap WHERE id=? AND grant_id=? AND expires>? AND verified=0',digest(nonce),digest(grant),self.store.clock())
  if not b or b['embed_session']:return deny()
  raw=self.store.consume_embed(grant,'engine','chat',self.ttl['root'])
  if not raw:return deny()
  if self.store.run('UPDATE bootstrap SET embed_session=? WHERE id=? AND embed_session IS NULL',digest(raw),b['id']).rowcount!=1:return deny()
  sn=token();r=response('<!doctype html><title>Confirming embedded Chat</title><script nonce="'+sn+'">(async()=>{try{const r=await fetch("/_sso/embed-verify",{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({nonce:'+js(nonce)+'})});if(r.ok&&(await r.json()).verified===true)parent.postMessage({type:"swrlz-sso-embed-ready",nonce:'+js(nonce)+'},'+js(source)+')}catch{}})();</script>')
  r.headers['Referrer-Policy']='strict-origin';r.headers['Content-Security-Policy']="default-src 'none'; script-src 'nonce-"+sn+"'; connect-src 'self'; frame-ancestors "+source+"; base-uri 'none'"
  partition(r,EMBED,raw,self.ttl['root']);partition(r,EMODE,'1',self.ttl['mode']);return r
 async def embed_verify(self,req):
  target=self.apps['chat']['origin']
  if req.method!='POST' or not self.same_origin(req,target) or req.content_type!='application/json' or req.headers.get('Sec-Fetch-Site')!='same-origin' or req.cookies.get(EMODE)!='1':return deny()
  obj=await req.json();raw=req.cookies.get(EMBED);e=self.store.active_embed(raw,'chat');b=self.store.one('SELECT * FROM bootstrap WHERE id=? AND embed_session=? AND expires>?',digest(obj.get('nonce')),digest(raw),self.store.clock())
  if not e or not b or e['root']!=b['root']:return deny()
  self.store.run('UPDATE bootstrap SET verified=1 WHERE id=?',b['id']);audit('EMBED_VERIFIED');return no_store_json({'verified':True})
 async def partition_check(self,req):
  # A Set-Cookie header plus a successful third-party request is not enough:
  # older browsers may ignore Partitioned and create an ordinary SameSite=None
  # cookie. Verify absence in TOP-LEVEL Chat before allowing Engine navigation.
  parent=self.apps['engine']['origin'];u=urlsplit(req.headers.get('Referer',''));nonce=req.query.get('nonce')
  if req.method!='GET' or req.headers.get('Sec-Fetch-Mode')!='navigate' or req.headers.get('Sec-Fetch-Dest')!='document' or u.scheme+'://'+u.netloc!=parent:return deny()
  b=self.store.one('SELECT b.* FROM bootstrap b JOIN roots r ON r.id=b.root JOIN sessions s ON s.id=b.source_session AND s.root=b.root WHERE b.id=? AND b.expires>? AND b.verified=1 AND b.partition_verified=0 AND r.revoked=0 AND r.expires>? AND s.expires>?',digest(nonce),self.store.clock(),self.store.clock(),self.store.clock())
  if not b:return deny()
  supported=not (req.cookies.get(EMBED) or req.cookies.get(EMODE))
  self.store.run('UPDATE bootstrap SET partition_verified=? WHERE id=? AND partition_verified=0',1 if supported else -1,b['id'])
  if not supported:self.store.run('DELETE FROM embed_sessions WHERE id=?',b['embed_session'])
  out=redirect(parent+'/_sso/bootstrap-finish?'+urlencode({'nonce':nonce}))
  if not supported:
   for name in (EMBED,EMODE):
    partition(out,name,'',0);out.headers.add('Set-Cookie',name+'=; Secure; HttpOnly; SameSite=None; Path=/; Max-Age=0')
  return out
 async def bootstrap_finish(self,req):
  if req.method!='GET' or req.headers.get('Sec-Fetch-Dest')!='document':return deny()
  raw=req.cookies.get(APP);session=self.store.active(raw,'engine');nonce=req.query.get('nonce')
  b=self.store.one('SELECT * FROM bootstrap WHERE id=? AND source_session=? AND expires>?',digest(nonce),digest(raw),self.store.clock())
  if not session or not b or b['root']!=session['root'] or b['partition_verified']==0 or not local_return(b['return_path']):return deny()
  if self.store.run('DELETE FROM bootstrap WHERE id=?',b['id']).rowcount!=1:return deny()
  if b['partition_verified']==1:audit('EMBED_PARTITION_ISOLATED');return first_party_continue(self.apps['engine']['origin']+b['return_path'])
  target=self.apps['chat']['origin'];r=response('<!doctype html><title>Embedded Chat unavailable</title><h1>Embedded Chat unavailable</h1><p>Your browser did not isolate the embedded cookie. The canary refused the unpartitioned session.</p><p><a href="'+target+'/_sso/start" target="_blank" rel="noopener noreferrer">Open Chat separately</a></p><form method="post" action="/_sso/legacy"><input type="hidden" name="return" value="'+html.escape(b['return_path'],quote=True)+'"><button>Return to existing Basic Auth mode</button></form>');r.headers['Referrer-Policy']='strict-origin';return r
 async def legacy(self,req,app):
  origin=self.apps[app]['origin']
  if req.method!='POST' or not self.same_origin(req,origin) or req.content_type!='application/x-www-form-urlencoded':return deny()
  nxt=(await req.post()).get('return','/');nxt=nxt if local_return(nxt) else '/'
  if app=='engine':
   target=self.apps['chat']['origin'];sn=token();r=response('<!doctype html><title>Returning to Basic Auth</title><iframe id="f" hidden src="'+target+'/_sso/legacy-embed"></iframe><p>Returning to existing Basic Auth.</p><script nonce="'+sn+'">const f=document.getElementById("f"),go=()=>location.replace('+js(origin+nxt)+');window.addEventListener("message",e=>{if(e.origin==='+js(target)+'&&e.source===f.contentWindow&&e.data?.type==="swrlz-sso-legacy-cleared")go()});setTimeout(go,1500);</script>');r.headers['Referrer-Policy']='strict-origin';r.headers['Content-Security-Policy']="default-src 'none';script-src 'nonce-"+sn+"';frame-src "+target+";frame-ancestors 'none';base-uri 'none'"
  else:r=first_party_continue(origin+nxt)
  clearcookie(r,APP);clearcookie(r,MODE);clearcookie(r,ATTEMPT);return r
 async def legacy_embed(self,req):
  parent=self.apps['engine']['origin'];u=urlsplit(req.headers.get('Referer',''))
  if req.method!='GET' or req.headers.get('Sec-Fetch-Dest')!='iframe' or u.scheme+'://'+u.netloc!=parent:return deny()
  sn=token();r=response('<!doctype html><script nonce="'+sn+'">parent.postMessage({type:"swrlz-sso-legacy-cleared"},'+js(parent)+')</script>');r.headers['Content-Security-Policy']="default-src 'none';script-src 'nonce-"+sn+"';frame-ancestors "+parent+";base-uri 'none'";partition(r,EMBED,'',0);partition(r,EMODE,'',0);return r
 async def app(self,req,app):
  origin=self.apps[app]['origin'];path=req.path
  if not self.host_ok(req,origin) or req.headers.get(HDR_USER):return deny()
  if path=='/_sso/start' and req.method=='GET':return self.auth_start(req,app,req.query.get('return','/'))
  if path=='/_sso/callback' and req.method=='GET':return await self.callback(req,app)
  if path=='/_sso/logout' and req.method=='GET':return redirect(self.login_origin+'/_sso/logout')
  if path=='/_sso/legacy':return await self.legacy(req,app)
  if path=='/_sso/embed-accept' and app=='chat':return await self.embed_accept(req)
  if path=='/_sso/embed-verify' and app=='chat':return await self.embed_verify(req)
  if path=='/_sso/partition-check' and app=='chat':return await self.partition_check(req)
  if path=='/_sso/bootstrap-finish' and app=='engine':return await self.bootstrap_finish(req)
  if path=='/_sso/legacy-embed' and app=='chat':return await self.legacy_embed(req)
  if path.startswith('/_sso/'):return deny(404)
  raw=req.cookies.get(APP);session=self.store.active(raw,app);embed_raw=req.cookies.get(EMBED);embedded=self.store.active_embed(embed_raw,app)
  if embedded and (req.cookies.get(EMODE)!='1' or not self.embed_scope(req,self.apps[app],embedded)):embedded=None
  if embedded:session=embedded;raw=embed_raw
  else:
   # Do not use a normal top-level app session for an external iframe even if
   # this browser evaluates the two distinct domain hosts as same-site.
   if req.headers.get('Sec-Fetch-Dest')=='iframe' and req.headers.get('Sec-Fetch-Site')!='same-origin':session=None
   embedded=None
  ws=req.headers.get('Upgrade','').lower()=='websocket'
  if not session:
   if req.method=='GET' and not ws and req.headers.get('Sec-Fetch-Mode')=='navigate' and req.headers.get('Sec-Fetch-Dest')=='document':return self.auth_start(req,app,req.rel_url.raw_path_qs)
   return deny(401)
  if (ws or req.method not in SAFE_METHODS) and not self.same_origin(req,origin):return deny()
  if app=='engine':
   if ws or req.method not in ('GET','HEAD'):return deny(403)
   return await self.engine_static(req)
  if ws:return await self.websocket(req,app,raw,embedded=bool(embedded))
  return await self.proxy(req,app,raw,embedded=embedded)
 async def engine_static(self,req):
  path=req.path;rel='index.html' if path=='/' else path.lstrip('/')
  if not rel or any(x in ('','.','..') or x.startswith('.') for x in rel.split('/')) or Path(rel).suffix.lower() not in STATIC_EXT:return deny(404)
  f=self.docroot/rel
  if f.resolve()!=f or not f.is_file():return deny(404)
  if not self.fixture and os.access(f,os.W_OK):return deny(503)
  return web.FileResponse(f,headers={'Cache-Control':'private, no-cache','X-Content-Type-Options':'nosniff'})
 def request_headers(self,req):
  h=super().request_headers(req);h={k:v for k,v in h.items() if not k.lower().startswith('x-swrlz-ingress-')}
  chat=self.apps['chat']['origin'];h['Host']=canonical_host(chat);h['X-Forwarded-Host']=canonical_host(chat);h['X-Forwarded-Proto']='https';h['X-Forwarded-Port']=str(urlsplit(chat).port or 443);return h
 async def start(self):
  await self.init();self.runners=[];self.cleanup_task=asyncio.create_task(self.periodic_cleanup());os.umask(0o077)
  async def serve(path,handler,mode):
   require(not path.exists(),'socket path already exists; admin cleanup required')
   a=web.Application(client_max_size=1024*1024,middlewares=[fail_closed]);a.router.add_route('*','/{tail:.*}',handler);r=web.AppRunner(a,access_log=None,shutdown_timeout=5);await r.setup();self.runners.append(r);await web.UnixSite(r,str(path)).start();os.chmod(path,mode)
  async def exchange_only(req):return await self.exchange(req) if req.path=='/exchange' else deny(404)
  await serve(Path(self.private_socket),exchange_only,0o600)
  await serve(self.paths['login'],self.login,0o660)
  for app in self.apps:
   async def handler(req,app=app):return await self.app(req,app)
   await serve(self.paths[app],handler,0o660)
 async def stop(self):
  await super().stop()
  for p in self.paths.values():p.unlink(missing_ok=True)

async def main(config):
 p=Path(config);st=p.stat();require(st.st_uid==0 and not st.st_mode&0o022 and stat.S_ISREG(st.st_mode),'config must be root-owned and not writable by service/group');cfg=json.loads(p.read_text());store=Store(str(Path(cfg['state_dir'])/'sessions.db'));g=CanaryGateway(cfg,store,fixture=False);stop=asyncio.Event();loop=asyncio.get_running_loop()
 for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
 try:await g.start();await stop.wait()
 finally:
  if hasattr(g,'runners'):await g.stop()
  store.db.close()
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--config',required=True);args=ap.parse_args();asyncio.run(main(args.config))
