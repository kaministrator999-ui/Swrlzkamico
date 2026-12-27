"""Executable integration tests: synthetic local upstreams and credentials only."""
import asyncio, hashlib, html, json, os, ssl, subprocess, tempfile, time
from pathlib import Path
from aiohttp import ClientSession, ClientTimeout, CookieJar, DummyCookieJar, TCPConnector, UnixConnector, WSMsgType, web
from gateway import Gateway, Store, APP, ROOT, ATTEMPT, LOGIN, CSRF, EMBED, token, digest
from playwright.async_api import async_playwright

ENGINE='https://engine.test:18443'; CHAT='https://chat.test:18444'; LOGIN_ORIGIN='https://login.test:18445';
if os.environ.get('LOOPBACK_IP'):ENGINE='https://127.0.0.1:18443';CHAT='https://127.0.0.2:18444';LOGIN_ORIGIN='https://127.0.0.3:18445'
PASSWORD='synthetic-fixture-only-'+token()
class Clock:
 def __init__(self):self.offset=0
 def __call__(self):return time.time()+self.offset
async def upstream(req):
 if req.headers.get('Upgrade','').lower()=='websocket':
  ws=web.WebSocketResponse();await ws.prepare(req)
  async for msg in ws:
   if msg.type==WSMsgType.TEXT:await ws.send_str('echo:'+msg.data)
  return ws
 if req.path=='/set-cookie':
  r=web.Response(text='fixture');r.set_cookie('app_cookie','one');r.set_cookie(APP,'should-be-filtered',secure=True);return r
 if req.path=='/inspect':return web.json_response({'cookie':req.headers.get('Cookie',''),'authorization':req.headers.get('Authorization',''),'forwarded':req.headers.get('X-Forwarded-User',''),'data':(await req.read()).decode(errors='replace')})
 return web.Response(text='<!doctype html><title>Protected fixture</title><p>Protected app test</p>',content_type='text/html')
class Resolver:
 async def resolve(self,host,port=0,family=0):return [{'hostname':host,'host':'127.0.0.1','port':port,'family':2,'proto':0,'flags':0}]
 async def close(self):pass
async def main():
 with tempfile.TemporaryDirectory(prefix='ingress-stage-') as tmp:
  t=Path(tmp);os.chmod(t,0o700);key=t/'tls.key';cert=t/'tls.crt';
  subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=login.test','-addext','subjectAltName=DNS:login.test,DNS:engine.test,DNS:chat.test,IP:127.0.0.1,IP:127.0.0.2,IP:127.0.0.3,IP:127.0.0.4','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  salt=os.urandom(24);cfg={'staging_only':True,'username':'stage-owner','password_salt':salt.hex(),'password_hash':hashlib.pbkdf2_hmac('sha256',PASSWORD.encode(),salt,600000).hex(),'password_rounds':600000,'cert':str(cert),'key':str(key),'database':str(t/'sessions.db'),'private_tcp_port':18448,'experimental_partitioned_embed':{'engine':'chat'},'login_origin':LOGIN_ORIGIN,'apps':{'engine':{'origin':ENGINE,'upstream':'http://127.0.0.1:18446','exchange_secret':token()},'chat':{'origin':CHAT,'upstream':'http://127.0.0.1:18447','exchange_secret':token()}},'ttl':{'root':600,'app':180,'attempt':90,'code':20,'login':60}}
  clock=Clock();store=Store(cfg['database'],clock);g=Gateway(cfg,store);ups=[]
  for port in (18446,18447):
   a=web.Application();a.router.add_route('*','/{tail:.*}',upstream);r=web.AppRunner(a,access_log=None);await r.setup();await web.TCPSite(r,'127.0.0.1',port).start();ups.append(r)
  try:
   await g.start();print('LOCAL_TLS_LISTENERS_READY',flush=True)
   attacker=web.Application()
   async def attacker_page(_):return web.Response(text='<!doctype html><iframe name=forbidden src="'+CHAT+'/private"></iframe>',content_type='text/html')
   attacker.router.add_get('/',attacker_page);ar=web.AppRunner(attacker,access_log=None);await ar.setup();tctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tctx.load_cert_chain(cert,key);await web.TCPSite(ar,'127.0.0.4',18449,ssl_context=tctx).start();ups.append(ar)
   connector=TCPConnector(ssl=False,resolver=Resolver());http=ClientSession(connector=connector,cookie_jar=CookieJar(unsafe=True),trust_env=False,timeout=ClientTimeout(total=10))
   try:
    # Unauthenticated assets/API and WebSocket cannot bypass gateway.
    for origin in (ENGINE,CHAT):
     for path in ('/','/assets/private.js','/api/private','/ws','/_sso/../priv','/_sso/exchange'):
      async with http.get(origin+path,allow_redirects=False) as r:assert r.status in (401,404),(path,r.status)
     async with http.get(origin+'/oauth/callback?code=fake&state=fake',headers={'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document'},allow_redirects=False) as r:assert r.status==401
     async with http.post(origin+'/api/private',data='bad',allow_redirects=False) as r:assert r.status==401
     try:
      unauthorized=await http.ws_connect(origin.replace('https','wss')+'/ws',origin=origin);await unauthorized.close();raise AssertionError('unauthenticated websocket accepted')
     except Exception as exc:assert getattr(exc,'status',None)==401
    print('UNAUTH_HTTP_WS_BLOCKED',flush=True)
    # Real HTTP redirects + cookies via TLS, not simulated request handling.
    nav={'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document'}
    async with http.get(ENGINE+'/private?view=1',headers=nav) as r:
     assert str(r.url).startswith(LOGIN_ORIGIN);body=await r.text();assert 'Server sign in' in body;csrf=body.split('name="csrf" value="')[1].split('"')[0]
    async with http.post(LOGIN_ORIGIN+'/_sso/login',data={'username':'stage-owner','password':PASSWORD,'csrf':csrf},headers={'Origin':ENGINE},allow_redirects=False) as r:assert r.status==403
    async with http.post(LOGIN_ORIGIN+'/_sso/login',data={'username':'stage-owner','password':PASSWORD,'csrf':'bad'},headers={'Origin':LOGIN_ORIGIN},allow_redirects=False) as r:assert r.status==403
    async with http.post(LOGIN_ORIGIN+'/_sso/login',data={'username':'stage-owner','password':'wrong-fixture','csrf':csrf},headers={'Origin':LOGIN_ORIGIN},allow_redirects=False) as r:assert r.status==401
    async with http.post(LOGIN_ORIGIN+'/_sso/login',data={'username':'stage-owner','password':PASSWORD,'csrf':csrf},headers={'Origin':LOGIN_ORIGIN}) as r:
     assert r.status==200;body=await r.text();assert 'Server sign in complete' in body;next_url=html.unescape(body.split('href="')[1].split('"')[0])
    async with http.get(next_url,headers=nav) as r:assert r.status==200 and str(r.url)==ENGINE+'/private?view=1';assert 'Protected app test' in await r.text()
    async with http.get(CHAT+'/private',headers=nav) as r:assert r.status==200 and str(r.url)==CHAT+'/private';assert 'Protected app test' in await r.text()
    assert store.one('SELECT count(*) as c FROM roots')['c']==1
    print('REAL_TLS_ONE_LOGIN_TWO_ORIGINS',flush=True)
    # App cookies must not reach upstream, existing app auth and private cookies survive.
    async with http.get(ENGINE+'/set-cookie') as r:assert r.status==200;assert 'should-be-filtered' not in str(r.headers.getall('Set-Cookie',[]))
    async with http.get(ENGINE+'/inspect',headers={'Authorization':'Bearer synthetic-app-token','X-Forwarded-User':'spoof'}) as r:
     data=await r.json();assert APP not in data['cookie'] and ROOT not in data['cookie'] and data['authorization']=='Bearer synthetic-app-token' and not data['forwarded'];assert 'app_cookie=one' in data['cookie']
    async with http.get(CHAT+'/inspect') as r:assert not (await r.json())['cookie']
    async with http.get(ENGINE+'/inspect',headers={'Authorization':'Basic c3ludGhldGljOnN5bnRoZXRpYw=='}) as r:assert not (await r.json())['authorization']
    async with http.post(ENGINE+'/inspect',data='test',headers={'Origin':CHAT}) as r:assert r.status==403
    async with http.post(ENGINE+'/inspect',data='test',headers={'Origin':ENGINE}) as r:assert r.status==200;assert (await r.json())['data']=='test'
    ws=await http.ws_connect(ENGINE.replace('https','wss')+'/ws',origin=ENGINE);await ws.send_str('hello');assert (await ws.receive()).data=='echo:hello'
    try:
     ws_bad=await http.ws_connect(ENGINE.replace('https','wss')+'/ws',origin=CHAT);await ws_bad.close();raise AssertionError('wrong-origin WS accepted')
    except Exception as exc:assert getattr(exc,'status',None)==403
    print('PROXY_COOKIE_AUTH_PRESERVATION_AND_WS_ORIGIN',flush=True)
    # Root cookie only on gateway; app session only on its host. Durability across store reopen.
    jar=http.cookie_jar
    from yarl import URL
    ec=jar.filter_cookies(URL(ENGINE));cc=jar.filter_cookies(URL(CHAT));gc=jar.filter_cookies(URL(LOGIN_ORIGIN));assert APP in ec and APP in cc and ROOT not in ec and ROOT not in cc and ROOT in gc and APP not in gc
    assert ec[APP].value!=cc[APP].value;raw=gc[ROOT].value;es=ec[APP].value;cs=cc[APP].value
    reopened=Store(cfg['database'],clock);assert reopened.active(es,'engine') and reopened.active(cs,'chat') and not reopened.active(es,'chat');reopened.db.close()
    await ws.close();await g.stop();store.db.close();store=Store(cfg['database'],clock);g=Gateway(cfg,store);await g.start()
    async with http.get(ENGINE+'/private') as r:assert r.status==200
    async with http.get(CHAT+'/private') as r:assert r.status==200
    ws=await http.ws_connect(ENGINE.replace('https','wss')+'/ws',origin=ENGINE)
    state=token();code=token();store.run('INSERT INTO attempts VALUES(?,?,?,?)',digest(state),'engine','/private',clock()+90);store.run('INSERT INTO codes VALUES(?,?,?,?,?)',digest(code),'engine',digest(state),digest(raw),clock()+20)
    # Real private authenticated socket: wrong client, wrong state, callback, code replay denied.
    async with ClientSession(trust_env=False) as private:
     payload={'client':'engine','state':state,'code':code,'redirect_uri':ENGINE+'/_sso/callback'}
     async def exchange(payload,secret):
      async with private.post('http://127.0.0.1:18448/exchange',json=payload,headers={'Authorization':'Bearer '+secret}) as r:return r.status,await r.text()
     assert (await exchange(payload,cfg['apps']['chat']['exchange_secret']))[0]==401
     assert (await exchange({**payload,'redirect_uri':CHAT+'/_sso/callback'},cfg['apps']['engine']['exchange_secret']))[0]==403
     assert (await exchange({**payload,'state':token()},cfg['apps']['engine']['exchange_secret']))[0]==403
     assert (await exchange(payload,cfg['apps']['engine']['exchange_secret']))[0]==200
     assert (await exchange(payload,cfg['apps']['engine']['exchange_secret']))[0]==403
     expired=token();state2=token();store.run('INSERT INTO attempts VALUES(?,?,?,?)',digest(state2),'engine','/private',clock()+90);store.run('INSERT INTO codes VALUES(?,?,?,?,?)',digest(expired),'engine',digest(state2),digest(raw),clock()+20);clock.offset+=21
     assert (await exchange({**payload,'state':state2,'code':expired},cfg['apps']['engine']['exchange_secret']))[0]==403
    # Scoped embedded grant issuance/access: exact Engine CSRF origin and Chat audience.
    async with http.post(ENGINE+'/_sso/embed-start',data={'target':'chat'},headers={'Origin':CHAT}) as r:assert r.status==403
    async with http.post(ENGINE+'/_sso/embed-start',data={'target':'chat'},headers={'Origin':ENGINE}) as r:
     assert r.status==200;form=await r.text();embedded_grant=form.split('name="grant" value="')[1].split('"')[0]
    hdr={'Origin':CHAT,'Sec-Fetch-Dest':'iframe'}
    async with http.post(CHAT+'/_sso/embed-accept',data={'source':'engine','grant':embedded_grant},headers=hdr) as r:assert r.status==403
    hdr={'Origin':ENGINE,'Sec-Fetch-Dest':'iframe'}
    async with http.post(CHAT+'/_sso/embed-accept',data={'source':'engine','grant':embedded_grant},headers=hdr) as r:
     assert r.status==200;cookie=r.headers['Set-Cookie'];assert 'Partitioned' in cookie and 'HttpOnly' in cookie and 'Secure' in cookie and 'SameSite=None' in cookie;embed_session=cookie.partition('=')[2].split(';')[0]
    async with http.post(CHAT+'/_sso/embed-accept',data={'source':'engine','grant':embedded_grant},headers=hdr) as r:assert r.status==403
    assert store.active_embed(embed_session,'chat') and not store.active_embed(embed_session,'engine')
    # An embed token is not sufficient to authenticate top-level or wrong-parent requests.
    async with ClientSession(connector=TCPConnector(ssl=False,resolver=Resolver()),cookie_jar=DummyCookieJar(),trust_env=False) as isolated:
     async with isolated.get(CHAT+'/private',headers={'Cookie':EMBED+'='+embed_session,'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document'},allow_redirects=False) as r:assert r.status!=200
     async with isolated.get(CHAT+'/private',headers={'Cookie':EMBED+'='+embed_session,'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'iframe','Sec-Fetch-Site':'cross-site','Referer':'https://attacker.test/'},allow_redirects=False) as r:assert r.status==401
    assert not any(PASSWORD in str(tuple(row)) or raw in str(tuple(row)) or es in str(tuple(row)) for table in ('roots','sessions','codes','attempts','challenges','embed_sessions','embed_grants','rate') for row in store.db.execute('SELECT * FROM '+table))
    async with http.get(LOGIN_ORIGIN+'/_sso/logout') as r:logout=(await r.text()).split('name="csrf" value="')[1].split('"')[0]
    async with http.post(LOGIN_ORIGIN+'/_sso/logout',data={'csrf':logout},headers={'Origin':ENGINE}) as r:assert r.status==403
    async with http.post(LOGIN_ORIGIN+'/_sso/logout',data={'csrf':'bad'},headers={'Origin':LOGIN_ORIGIN}) as r:assert r.status==403
    async with http.post(LOGIN_ORIGIN+'/_sso/logout',data={'csrf':logout},headers={'Origin':LOGIN_ORIGIN}) as r:assert r.status==200
    assert not store.active(es,'engine') and not store.active(cs,'chat') and not store.active_embed(embed_session,'chat')
    msg=await asyncio.wait_for(ws.receive(),3);assert msg.type in (WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.CLOSING);await ws.close()
    # Separate app/root expiry and expired app replay guard.
    rt,st=token(),token();store.run('INSERT INTO roots VALUES(?,?,?,0)',digest(rt),clock()+600,digest(token()));store.run('INSERT INTO sessions VALUES(?,?,?,?)',digest(st),'engine',digest(rt),clock()+180);clock.offset+=181;assert store.root(rt) and not store.active(st,'engine');clock.offset+=420;assert not store.root(rt)
    print('DURABLE_ATOMIC_EXCHANGE_CSRF_REVOKE_WS_AND_NO_PASSWORD_OR_RAW_SESSIONS_IN_DB',flush=True)
   finally:await http.close()
   # Actual local TLS browser, no network interception. Test-only self-issued cert ignored.
   if os.environ.get('CHROMIUM'):
    async with async_playwright() as p:
     browser=await p.chromium.launch(executable_path=os.environ['CHROMIUM'],headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--no-proxy-server','--host-resolver-rules=MAP *.test 127.0.0.1,EXCLUDE localhost','--disable-features=NetworkServiceSandbox','--single-process','--test-third-party-cookie-phaseout'])
     ctx=await browser.new_context(ignore_https_errors=True);page=await ctx.new_page();
     from urllib.parse import urlsplit
     async def observation(r):
      u=urlsplit(r.url);hh=await r.headers_array();print('BROWSER_RESPONSE',r.status,u.netloc,u.path,'set-cookie names',[h['value'].split('=',1)[0] for h in hh if h['name'].lower()=='set-cookie'],flush=True)
     page.on('response',observation)
     async def trace_request(r):
      u=urlsplit(r.url);h=await r.all_headers();print('BROWSER_REQUEST',r.method,u.netloc,u.path,'origin',h.get('origin'),'cookie_names',[c.split('=',1)[0].strip() for c in h.get('cookie','').split(';') if c],flush=True)
     page.on('request',trace_request)
     await page.goto(ENGINE+'/private');await page.get_by_role('textbox',name='Username').fill('stage-owner');await page.get_by_label('Password').fill(PASSWORD);await page.get_by_role('button',name='Sign in').click();await page.wait_for_timeout(500);print('BROWSER_AFTER_CLICK',urlsplit(page.url).netloc,urlsplit(page.url).path,await page.title(),'cookies',[(x['domain'],x['name']) for x in await ctx.cookies()],flush=True);await page.wait_for_url(ENGINE+'/private',timeout=12000);assert await page.title()=='Protected fixture'
     # Actual cross-site iframe: parent already authorized; no second password or global app session.
     await page.goto(ENGINE+'/_sso/embed-demo');await page.get_by_role('button',name='Open embedded workspace').click();frame=page.frame_locator('iframe[name=connected-app]');await frame.get_by_text('Protected app test').wait_for(timeout=12000)
     cdp=await ctx.new_cdp_session(page);allcookies=(await cdp.send('Network.getAllCookies'))['cookies'];embedded=[c for c in allcookies if c['name']==EMBED];assert embedded and embedded[0].get('partitionKey'),[(c['name'],bool(c.get('partitionKey'))) for c in allcookies];assert embedded[0]['httpOnly'] and embedded[0]['secure'];assert not any(c['domain']==urlsplit(CHAT).hostname and c['name']==APP for c in allcookies)
     assert await frame.locator('body').evaluate("async()=>{let r=await fetch('/inspect');return r.status}")==200
     assert await frame.locator('body').evaluate("async()=>{let w=new WebSocket(location.origin.replace('https','wss')+'/ws');return await new Promise((resolve,reject)=>{w.onopen=()=>w.send('embedded');w.onmessage=e=>{w.close();resolve(e.data)};w.onerror=reject})}")=='echo:embedded';print('ACTUAL_CHROMIUM_PARTITIONED_EMBED_NO_SECOND_LOGIN',flush=True)
     await page.screenshot(path='browser-embedded.png');
     if os.environ.get('LOOPBACK_IP'):
      await page.goto('https://127.0.0.4:18449/');await page.wait_for_timeout(400);
      for f in page.frames:
       if f!=page.main_frame:assert 'Protected app test' not in await f.locator('body').inner_text()
      print('ACTUAL_CHROMIUM_WRONG_PARENT_DENIED',flush=True)
     await page.goto(CHAT+'/private');assert await page.title()=='Protected fixture';
     ec=await ctx.cookies(ENGINE);cc=await ctx.cookies(CHAT);gc=await ctx.cookies(LOGIN_ORIGIN)
     assert [x['name'] for x in ec]==[APP] and [x['name'] for x in cc if x['name']!=EMBED]==[APP];assert ROOT in [x['name'] for x in gc] and CSRF in [x['name'] for x in gc];assert all(x['secure'] and x['httpOnly'] and x['sameSite']=='Lax' and not x['domain'].startswith('.') for x in ec+cc+gc if x['name']!=EMBED);assert ec[0]['value']!=next(x['value'] for x in cc if x['name']==APP);assert await page.evaluate('document.cookie')=='';assert await page.evaluate('localStorage.length + sessionStorage.length')==0
     assert await page.evaluate("async(u)=>{let w=new WebSocket(u);return await new Promise((resolve,reject)=>{w.onopen=()=>w.send('browser');w.onmessage=e=>{w.close();resolve(e.data)};w.onerror=reject})}",CHAT.replace('https','wss')+'/ws')=='echo:browser'
     await page.screenshot(path=os.environ.get('SCREENSHOT','browser-protected.png'));await page.goto(LOGIN_ORIGIN+'/_sso/logout');await page.get_by_role('button').click();assert 'Signed out all server pages' in await page.locator('body').inner_text();await page.goto(ENGINE+'/private');assert await page.title()=='Staging server sign in';await browser.close();print('ACTUAL_CHROMIUM_TLS_ONE_LOGIN_COOKIES_WS_LOGOUT_PASS',flush=True)
   else:print('BROWSER_SKIPPED_NO_CHROMIUM',flush=True)
  finally:
   await g.stop();store.db.close()
   for r in ups:await r.cleanup()
if __name__=='__main__':asyncio.run(main())
