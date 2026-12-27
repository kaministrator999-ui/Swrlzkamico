"""Reviewed protocol primitives derived from #626; service entrypoint is canary_gateway.py.

Separate HTTPS app origins reverse proxy test/staging backends. Browser credentials
never leave the login origin. A Unix-socket exchange authenticates app adapters.
SQLite persists opaque token digests and atomically consumes authorization codes.
"""
from __future__ import annotations
import argparse, asyncio, hashlib, hmac, html, json, os, re, secrets, sqlite3, ssl, stat, time
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from aiohttp import ClientError, ClientSession, ClientTimeout, DummyCookieJar, UnixConnector, WSMsgType, web

ROOT='__Host-swrlz-sso-root'; ATTEMPT='__Host-swrlz-sso-attempt'; APP='__Host-swrlz-sso-app'; LOGIN='__Host-swrlz-sso-login'; CSRF='__Host-swrlz-sso-csrf'; EMBED='__Host-swrlz-sso-embed'
MODE='__Host-swrlz-sso-mode'; EMODE='__Host-swrlz-sso-embed-mode'
INTERNAL_COOKIES={ROOT,ATTEMPT,APP,LOGIN,CSRF,EMBED,MODE,EMODE}
SAFE_METHODS={'GET','HEAD','OPTIONS'}
HOP={'connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailer','transfer-encoding','upgrade','host','content-length'}
TOKEN_RE=re.compile(r'^[A-Za-z0-9_-]{43}$')

def token():return secrets.token_urlsafe(32)
def digest(x):return hashlib.sha256(x.encode()).hexdigest() if isinstance(x,str) and TOKEN_RE.fullmatch(x) else ''
def equal(a,b):return isinstance(a,str) and isinstance(b,str) and hmac.compare_digest(a,b)
def valid_path(p):return isinstance(p,str) and p.startswith('/') and not p.startswith('//') and '\\' not in p and not any(ord(x)<32 or ord(x)==127 for x in p) and not p.startswith('/_sso/')
def origin_local(origin):
 u=urlsplit(origin);return u.scheme=='https' and u.hostname and (u.hostname.endswith('.test') or u.hostname in {'127.0.0.1','127.0.0.2','127.0.0.3','localhost'}) and u.port and u.path=='' and not u.query and not u.fragment and not u.username and not u.password

def response(body='',status=200):return web.Response(text=body,status=status,content_type='text/html',headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"})
def redirect(where):r=response(status=303);r.headers['Location']=where;return r
def deny(status=403):return response('Request denied',status)
def setcookie(r,n,v,age):r.set_cookie(n,v,secure=True,httponly=True,samesite='Lax',path='/',max_age=age)
def clearcookie(r,n):setcookie(r,n,'',0)
def filtered_cookie(value):return '; '.join(part.strip() for part in value.split(';') if part.strip().partition('=')[0] not in INTERNAL_COOKIES and '=' in part)
def canonical_host(origin):return urlsplit(origin).netloc.lower()

@web.middleware
async def fail_closed(req,handler):
 try:return await handler(req)
 except web.HTTPException as exc:return deny(exc.status)
 except Exception:return deny(503) # never echo request body, URL, exception, or credentials

class Store:
 def __init__(self,path,clock=time.time):
  parent=Path(path).parent
  if parent.stat().st_uid!=os.getuid() or parent.stat().st_mode&0o077:raise ValueError('stage database directory must be private and owned by service user')
  fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);st=os.fstat(fd);os.close(fd)
  if st.st_uid!=os.getuid() or st.st_mode&0o077 or not stat.S_ISREG(st.st_mode):raise ValueError('stage database must be private regular file')
  self.clock=clock;self.db=sqlite3.connect(path,isolation_level=None);self.db.row_factory=sqlite3.Row
  self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA foreign_keys=ON');self.db.execute('PRAGMA busy_timeout=5000')
  self.db.executescript('''CREATE TABLE IF NOT EXISTS roots(id TEXT PRIMARY KEY,expires REAL NOT NULL,csrf TEXT NOT NULL,revoked INTEGER NOT NULL DEFAULT 0);
  CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY,app TEXT NOT NULL,next TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS challenges(id TEXT PRIMARY KEY,state TEXT NOT NULL,csrf TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS codes(id TEXT PRIMARY KEY,app TEXT NOT NULL,state TEXT NOT NULL,root TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,app TEXT NOT NULL,root TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS embed_grants(id TEXT PRIMARY KEY,source TEXT NOT NULL,target TEXT NOT NULL,source_session TEXT NOT NULL,root TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS embed_sessions(id TEXT PRIMARY KEY,source TEXT NOT NULL,target TEXT NOT NULL,root TEXT NOT NULL,expires REAL NOT NULL);
  CREATE TABLE IF NOT EXISTS bootstrap(id TEXT PRIMARY KEY,grant_id TEXT NOT NULL,root TEXT NOT NULL,source_session TEXT NOT NULL,return_path TEXT NOT NULL,embed_session TEXT,expires REAL NOT NULL,verified INTEGER NOT NULL DEFAULT 0,partition_verified INTEGER NOT NULL DEFAULT 0);
  CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS rate(key TEXT PRIMARY KEY,attempts INTEGER NOT NULL,expires REAL NOT NULL);''')
 def one(self,q,*params):return self.db.execute(q,params).fetchone()
 def run(self,q,*params):return self.db.execute(q,params)
 def root(self,raw):return self.one('SELECT * FROM roots WHERE id=? AND expires>? AND revoked=0',digest(raw),self.clock())
 def attempt(self,state,app):return self.one('SELECT * FROM attempts WHERE id=? AND app=? AND expires>?',digest(state),app,self.clock())
 def active(self,raw,app):return self.one('SELECT s.* FROM sessions s JOIN roots r ON r.id=s.root WHERE s.id=? AND s.app=? AND s.expires>? AND r.expires>? AND r.revoked=0',digest(raw),app,self.clock(),self.clock())
 def rate_ok(self,key):
  self.db.execute('BEGIN IMMEDIATE')
  try:
   now=self.clock();r=self.one('SELECT * FROM rate WHERE key=?',key);count=r['attempts'] if r and r['expires']>now else 0;until=r['expires'] if count else now+60
   self.run('INSERT OR REPLACE INTO rate VALUES(?,?,?)',key,count+1,until);self.db.commit();return count<5
  except Exception:self.db.rollback();raise
 def exchange(self,app,state,code,age):
  now=self.clock();self.db.execute('BEGIN IMMEDIATE')
  try:
   c=self.one('SELECT c.*,a.next FROM codes c JOIN attempts a ON c.state=a.id JOIN roots r ON c.root=r.id WHERE c.id=? AND c.app=? AND c.state=? AND c.expires>? AND a.expires>? AND a.app=? AND r.expires>? AND r.revoked=0',digest(code),app,digest(state),now,now,app,now)
   if not c:self.db.rollback();return None
   self.run('DELETE FROM codes WHERE id=?',c['id']);self.run('DELETE FROM attempts WHERE id=?',c['state']);self.run('DELETE FROM codes WHERE state=?',c['state'])
   session=token();self.run('INSERT INTO sessions VALUES(?,?,?,?)',digest(session),app,c['root'],now+age);self.db.commit();return {'session':session,'next':c['next']}
  except Exception:self.db.rollback();raise
 def active_embed(self,raw,target):return self.one('SELECT e.* FROM embed_sessions e JOIN roots r ON r.id=e.root WHERE e.id=? AND e.target=? AND e.expires>? AND r.expires>? AND r.revoked=0',digest(raw),target,self.clock(),self.clock())
 def consume_embed(self,grant,source,target,age):
  now=self.clock();self.db.execute('BEGIN IMMEDIATE')
  try:
   row=self.one('SELECT e.* FROM embed_grants e JOIN roots r ON r.id=e.root JOIN sessions s ON s.id=e.source_session AND s.root=e.root AND s.app=e.source WHERE e.id=? AND e.source=? AND e.target=? AND e.expires>? AND r.revoked=0 AND r.expires>? AND s.expires>?',digest(grant),source,target,now,now,now)
   if not row:self.db.rollback();return None
   self.run('DELETE FROM embed_grants WHERE id=?',row['id']);raw=token();self.run('INSERT INTO embed_sessions VALUES(?,?,?,?,?)',digest(raw),source,target,row['root'],now+age);self.db.commit();return raw
  except Exception:self.db.rollback();raise
 def cleanup(self):
  now=self.clock();self.db.execute('BEGIN IMMEDIATE')
  try:
   for table in ('attempts','challenges','codes','sessions','embed_grants','embed_sessions','bootstrap','rate'):self.run(f'DELETE FROM {table} WHERE expires<=?',now)
   self.run('DELETE FROM roots WHERE expires<=?',now);self.db.commit()
  except Exception:self.db.rollback();raise

class Gateway:
 async def init(self):
  self.http=ClientSession(timeout=ClientTimeout(total=30),auto_decompress=False,trust_env=False,raise_for_status=False,cookie_jar=DummyCookieJar())
  self.private_base=('http://127.0.0.1:'+str(self.private_tcp_port)) if self.private_tcp_port else 'http://localhost'
  self.private=ClientSession(connector=UnixConnector(path=self.private_socket) if self.private_socket else None,timeout=ClientTimeout(total=3),trust_env=False,cookie_jar=DummyCookieJar())
 async def close(self):
  for ws in list(self.sockets):await ws.close(code=1001)
  if self.http:await self.http.close()
  if self.private:await self.private.close()
 def host_ok(self,req,origin):return req.host.lower()==canonical_host(origin) and req.secure
 def same_origin(self,req,origin):return equal(req.headers.get('Origin'),origin)
 def auth_url(self,app,state):return self.login_origin+'/_sso/authorize?'+urlencode({'client':app,'state':state,'redirect_uri':self.apps[app]['origin']+'/_sso/callback'})
 def begin(self,req,app):
  p=req.rel_url.raw_path_qs
  # Do not persist OAuth/Drive bearer material from a redirected request. The caller
  # must renew server ingress first, then restart its application OAuth flow.
  if any(k.lower() in {'code','state','token','access_token','refresh_token','id_token','credential','password','authorization','session','secret','key'} for k in req.query):return deny(401)
  if not valid_path(p):return deny()
  state=token();self.store.run('INSERT INTO attempts VALUES(?,?,?,?)',digest(state),app,p,self.store.clock()+self.ttl['attempt']);r=redirect(self.auth_url(app,state));setcookie(r,ATTEMPT,state,self.ttl['attempt']);return r
 async def exchange(self,req):
  # This handler is exposed exclusively on UnixSite; it is not registered on TLS public sites.
  if req.method!='POST' or req.content_type!='application/json':return deny()
  obj=await req.json();app=obj.get('client');item=self.apps.get(app)
  if not item or not equal(req.headers.get('Authorization'),'Bearer '+item['exchange_secret']):return deny(401)
  if obj.get('redirect_uri')!=item['origin']+'/_sso/callback':return deny()
  result=self.store.exchange(app,obj.get('state'),obj.get('code'),self.ttl['app']);return web.json_response(result,headers={'Cache-Control':'no-store'}) if result else deny()
 def embed_scope(self,req,item,row):
  if not row:return False
  parent=self.apps[row['source']]['origin'];site=req.headers.get('Sec-Fetch-Site','');dest=req.headers.get('Sec-Fetch-Dest','');mode=req.headers.get('Sec-Fetch-Mode','')
  ref=req.headers.get('Referer','');u=urlsplit(ref);ref_origin=u.scheme+'://'+u.netloc if u.scheme and u.netloc else ''
  # Partitioned cookie is NOT authorization to render top-level or in arbitrary parent.
  # Missing browser metadata fails closed; unsafe methods require exact target Origin.
  if req.headers.get('Upgrade','').lower()=='websocket':return self.same_origin(req,item['origin'])
  if mode=='navigate':return dest=='iframe' and (ref_origin==parent or (site=='same-origin' and ref_origin==item['origin']))
  return site=='same-origin' and dest!='document'
 def request_headers(self,req):
  # Never trust user supplied forwarding/identity headers, never forward ingress cookies.
  nominated={x.strip().lower() for x in req.headers.get('Connection','').split(',') if x.strip()}
  h={k:v for k,v in req.headers.items() if k.lower() not in HOP|nominated|{'cookie','x-original-url','x-rewrite-url'} and not k.lower().startswith(('x-forwarded-','x-sso-','x-real-ip','forwarded','sec-websocket-')) and not (k.lower()=='authorization' and v.lstrip().lower().startswith('basic '))}
  # Cached legacy ingress Basic credentials are intentionally not forwarded.
  c=filtered_cookie(req.headers.get('Cookie',''))
  if c:h['Cookie']=c
  return h
 async def proxy(self,req,app,raw,embedded=None):
  active=lambda:self.store.active_embed(raw,app) if embedded else self.store.active(raw,app)
  async def upload():
   async for chunk in req.content.iter_chunked(65536):
    if not active():break
    yield chunk
  upstream=self.apps[app]['upstream']+req.rel_url.raw_path_qs
  try:
   async with self.http.request(req.method,upstream,data=upload(),headers=self.request_headers(req),allow_redirects=False) as source:
    out=web.StreamResponse(status=source.status,reason=source.reason)
    for k,v in source.headers.items():
     if k.lower() in HOP:continue
     if k.lower()=='set-cookie' and v.partition('=')[0].strip() in INTERNAL_COOKIES:continue
     out.headers.add(k,v)
    if embedded:out.headers.add('Content-Security-Policy',"frame-ancestors "+self.apps[embedded['source']]['origin'])
    if not active():return deny(401)
    await out.prepare(req)
    while active():
     pending=asyncio.create_task(source.content.read(65536))
     try:
      while active() and not pending.done():await asyncio.wait({pending},timeout=.25)
      if not active():break
      data=pending.result()
      if not data:break
      await out.write(data)
     finally:
      if not pending.done():pending.cancel();await asyncio.gather(pending,return_exceptions=True)
    await out.write_eof();return out
  except (OSError,asyncio.TimeoutError,ClientError):return deny(503)
 async def websocket(self,req,app,raw,embedded=False):
  # Both handshake and every ongoing channel are subject to durable root revocation.
  upstream=self.apps[app]['upstream'].replace('http://','ws://',1)+req.rel_url.raw_path_qs
  protocols=[s.strip() for s in req.headers.get('Sec-WebSocket-Protocol','').split(',') if s.strip()]
  try: remote=await self.http.ws_connect(upstream,headers=self.request_headers(req),protocols=protocols,heartbeat=10)
  except Exception:return deny(503)
  ws=web.WebSocketResponse(protocols=[remote.protocol] if remote.protocol else [],heartbeat=10);await ws.prepare(req);self.sockets.add(ws)
  is_active=lambda:self.store.active_embed(raw,app) if embedded else self.store.active(raw,app)
  async def pipe(a,b):
   async for message in a:
    if not is_active():break
    if message.type==WSMsgType.TEXT:await b.send_str(message.data)
    elif message.type==WSMsgType.BINARY:await b.send_bytes(message.data)
    elif message.type in {WSMsgType.CLOSE,WSMsgType.ERROR}:break
  async def watch():
   while is_active():await asyncio.sleep(.25)
  tasks=[asyncio.create_task(pipe(ws,remote)),asyncio.create_task(pipe(remote,ws)),asyncio.create_task(watch())]
  try:
   _,pending=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
   for t in pending:t.cancel()
   await asyncio.gather(*tasks,return_exceptions=True)
  finally:self.sockets.discard(ws);await remote.close();await ws.close(code=1008 if not is_active() else 1000)
  return ws
 async def periodic_cleanup(self):
  while True:
   await asyncio.sleep(60);self.store.cleanup()
 async def stop(self):
  if hasattr(self,'cleanup_task'):
   self.cleanup_task.cancel();await asyncio.gather(self.cleanup_task,return_exceptions=True)
  await self.close()
  for runner in reversed(self.runners):await runner.cleanup()
  if self.private_socket:Path(self.private_socket).unlink(missing_ok=True)

