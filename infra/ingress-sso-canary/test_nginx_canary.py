"""Real isolated Nginx + Chromium + HTTP and WebSockets. Synthetic credentials only."""
from __future__ import annotations
import asyncio,base64,hashlib,json,os,re,ssl,subprocess,tempfile,time
from pathlib import Path
from aiohttp import ClientSession,ClientTimeout,CookieJar,DummyCookieJar,UnixConnector,WSMsgType,web
from playwright.async_api import async_playwright
from canary_gateway import CanaryGateway
from protocol_core import Store,APP,ROOT,CSRF,EMBED,MODE,EMODE,token,digest
from nginx_canary import fixture_config

ENGINE='https://127.0.0.1:18443';CHAT='https://127.0.0.2:18444';LOGIN='https://127.0.0.3:18445';RAW='https://127.0.0.4:18446';OWNER='stage-owner';PASSWORD='synthetic-'+token()
BASIC='Basic '+base64.b64encode((OWNER+':'+PASSWORD).encode()).decode()
async def upstream(req):
 assert req.headers.get('Host')=='127.0.0.2:18444'
 assert not any(k.lower().startswith('x-swrlz-ingress-') for k in req.headers)
 if req.headers.get('Upgrade','').lower()=='websocket':
  ws=web.WebSocketResponse();await ws.prepare(req)
  async for msg in ws:
   if msg.type==WSMsgType.TEXT:await ws.send_str('echo:'+msg.data)
  return ws
 if req.path=='/set-cookie':
  r=web.Response(text='fixture app cookie');r.set_cookie('fixture_app','preserved');r.set_cookie(MODE,'0',secure=True);return r
 if req.path=='/api/account/me':return web.Response(status=401,text='App auth required')
 if req.path=='/inspect':return web.json_response({'method':req.method,'body':(await req.read()).decode(),'cookie':req.headers.get('Cookie',''),'authorization':req.headers.get('Authorization',''),'origin':req.headers.get('Origin','')})
 return web.Response(text='<!doctype html><title>Chat fixture</title><p>Chat protected fixture</p>',content_type='text/html')

async def main():
 with tempfile.TemporaryDirectory(prefix='swrlz-canary-fixture-') as tmp:
  d=Path(tmp);os.chmod(d,0o700);state=d/'state';sock=d/'sockets';root=d/'www';state.mkdir(mode=0o700);sock.mkdir(mode=0o750);root.mkdir(mode=0o700)
  (root/'index.html').write_text('<!doctype html><title>Engine fixture</title><p>Engine protected fixture</p><iframe id="chat" src="'+CHAT+'/?forgeEmbed=1"></iframe>');(root/'asset.js').write_text('/* fixture */');(root/'.env').write_text('fixture-not-served')
  cert=d/'cert.pem';key=d/'key.pem';subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=127.0.0.3','-addext','subjectAltName=IP:127.0.0.1,IP:127.0.0.2,IP:127.0.0.3,IP:127.0.0.4','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
  # Native Nginx verifies this synthetic crypt hash, service never opens this file.
  crypt=subprocess.run(['openssl','passwd','-6','-stdin'],input=(PASSWORD+'\n').encode(),capture_output=True,check=True).stdout.decode().strip();ht=d/'fixture.htpasswd';ht.write_text(OWNER+':'+crypt+'\n');os.chmod(ht,0o600)
  cfg={'mode':'fixture','login_origin':LOGIN,'owner_username':OWNER,'nginx_trust':token(),'upstream_read_timeout':600,'state_dir':str(state),'socket_dir':str(sock),'engine_docroot':str(root),'apps':{'engine':{'origin':ENGINE},'chat':{'origin':CHAT,'upstream':'http://127.0.0.1:18776'}},'ttl':{'root':600,'app':300,'attempt':90,'code':30,'login':60,'mode':1200}}
  s=Store(str(state/'sessions.db'));g=CanaryGateway(cfg,s,fixture=True);a=web.Application();a.router.add_route('*','/{tail:.*}',upstream);runner=web.AppRunner(a,access_log=None);await runner.setup();await web.TCPSite(runner,'127.0.0.1',18776).start();await g.start()
  conf=d/'nginx.conf';legacy=fixture_config(d,(ENGINE,CHAT,LOGIN),cert,key,ht,root,'http://127.0.0.1:18776',False,cfg['nginx_trust']);candidate=fixture_config(d,(ENGINE,CHAT,LOGIN),cert,key,ht,root,'http://127.0.0.1:18776',True,cfg['nginx_trust'])
  conf.write_text(legacy)
  nginx=os.environ.get('NGINX','/usr/sbin/nginx')
  def test_config():return subprocess.run([nginx,'-p',str(d),'-c',str(conf),'-t'],capture_output=True,timeout=10).returncode==0
  assert test_config(),'legacy fixture syntax'
  proc=await asyncio.create_subprocess_exec(nginx,'-p',str(d),'-c',str(conf),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
  async def reload(text):
   p=d/'next.conf';p.write_text(text);os.replace(p,conf);assert test_config(),'candidate config syntax';subprocess.run([nginx,'-p',str(d),'-c',str(conf),'-s','reload'],capture_output=True,check=True,timeout=10);await asyncio.sleep(.5)
  try:
   await asyncio.sleep(.3)
   async with ClientSession(cookie_jar=DummyCookieJar(),trust_env=False,timeout=ClientTimeout(total=10)) as h:
    async def status(url,headers=None,method='GET',data=None):
     async with h.request(method,url,headers=headers or {},data=data,ssl=False,allow_redirects=False) as r:return r.status,await r.read(),dict(r.headers)
    for origin in (ENGINE,CHAT,RAW):assert (await status(origin+'/'))[0]==401;assert (await status(origin+'/',{'Authorization':BASIC}))[0]==200
    # A malformed config is rejected before reload; existing Basic remains live.
    conf.write_text(candidate+'\nthis_is_invalid;');assert not test_config();assert (await status(ENGINE+'/'))[0]==401;conf.write_text(legacy);assert test_config()
    await reload(candidate)
    for origin in (ENGINE,CHAT,RAW):assert (await status(origin+'/'))[0]==401;assert (await status(origin+'/',{'Authorization':BASIC}))[0]==200
    for origin in (ENGINE,CHAT):assert (await status(origin+'/',{'Cookie':MODE+'=1'}))[0]==401
    assert (await status(ENGINE+'/_sso/start?return=//attacker.test/'))[0]==400
    assert (await status(ENGINE+'/_sso/start?return=/%2f/attacker.test/'))[0]==400
    assert (await status(ENGINE+'/_sso/start?return=/?code=fake'))[0]==400
    assert (await status(LOGIN+'/_sso/verify',{'X-Swrlz-Ingress-Verified-User':OWNER},'POST',{'csrf':'fake'}))[0]==401
    assert (await status(LOGIN+'/_sso/verify',{'Authorization':BASIC,'Origin':ENGINE},'POST',{'csrf':'fake'}))[0]==403
    # Direct socket caller cannot spoof trusted Nginx identity without private token.
    async with ClientSession(connector=UnixConnector(path=str(sock/'engine.sock')),trust_env=False) as direct:
     async with direct.get('http://localhost/_sso/start',headers={'Host':'127.0.0.1:18443','X-Swrlz-Ingress-Proto':'https','X-Swrlz-Ingress-Route':'engine'}) as r:assert r.status==403
    # Actual mode cookie cannot authorize expired app/root even with a forged marker.
    expired_root,expired_app=token(),token();s.run('INSERT INTO roots VALUES(?,?,?,0)',digest(expired_root),s.clock()-1,digest(token()));s.run('INSERT INTO sessions VALUES(?,?,?,?)',digest(expired_app),'engine',digest(expired_root),s.clock()+100)
    assert (await status(ENGINE+'/asset.js',{'Cookie':MODE+'=1; '+APP+'='+expired_app}))[0]==401
    live_root,old_app=token(),token();s.run('INSERT INTO roots VALUES(?,?,?,0)',digest(live_root),s.clock()+100,digest(token()));s.run('INSERT INTO sessions VALUES(?,?,?,?)',digest(old_app),'engine',digest(live_root),s.clock()-1)
    assert (await status(ENGINE+'/asset.js',{'Cookie':MODE+'=1; '+APP+'='+old_app}))[0]==401
    s.run('UPDATE roots SET revoked=1 WHERE id=?',digest(live_root))
    print('REAL_NGINX_LEGACY_DEFAULT_RAW_UNCHANGED_MARKER_FAIL_CLOSED_CSRF_OPEN_REDIRECT_EXPIRY_PASS',flush=True)
   # Real Chromium with native Basic only on the dedicated login origin. Actual
   # app origins retain independent cookie scope; third-party cookie phaseout flag.
   async with async_playwright() as p:
    chrome=os.environ['CHROMIUM'];b=await p.chromium.launch(executable_path=chrome,headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--no-proxy-server','--test-third-party-cookie-phaseout'])
    ctx=await b.new_context(ignore_https_errors=True,http_credentials={'username':OWNER,'password':PASSWORD,'origin':LOGIN,'send':'unauthorized'});page=await ctx.new_page();callbacks=[]
    page.on('request',lambda req:callbacks.append(req.url) if '/_sso/callback?' in req.url else None)
    await page.goto(ENGINE+'/_sso/start?return=/');await page.get_by_role('button',name='Sign in to server').click();await page.wait_for_url(ENGINE+'/',timeout=30000);assert await page.title()=='Engine fixture';frame=page.frame_locator('#chat');await frame.get_by_text('Chat protected fixture').wait_for(timeout=10000)
    assert s.one('SELECT count(*) AS n FROM roots WHERE revoked=0 AND expires>?',s.clock())['n']==1
    cdp=await ctx.new_cdp_session(page);cookies=(await cdp.send('Network.getAllCookies'))['cookies'];emb=[x for x in cookies if x['name']==EMBED];assert emb and emb[0].get('partitionKey') and emb[0]['secure'] and emb[0]['httpOnly'];assert not any(x['domain']=='127.0.0.2' and x['name']==APP for x in cookies)
    assert await frame.locator('body').evaluate("async()=>{let r=await fetch('/api/account/me');return r.status}")==401
    result=await frame.locator('body').evaluate("async()=>{let r=await fetch('/inspect',{method:'POST',headers:{'Content-Type':'text/plain','Authorization':'Bearer synthetic-app-token'},body:'fixture'});return await r.json()}");assert result['method']=='POST' and result['body']=='fixture' and result['authorization']=='Bearer synthetic-app-token' and '__Host-swrlz-sso-' not in result['cookie']
    assert await frame.locator('body').evaluate("async()=>{let w=new WebSocket(location.origin.replace('https','wss')+'/ws');return await new Promise((res,rej)=>{w.onopen=()=>w.send('embed');w.onmessage=e=>{w.close();res(e.data)};w.onerror=rej})}")=='echo:embed'
    # Separate top-level Chat uses existing root login, no extra native credentials.
    chat=await ctx.new_page();await chat.goto(CHAT+'/_sso/start?return=/');await chat.wait_for_url(CHAT+'/');assert await chat.title()=='Chat fixture';assert s.one('SELECT count(*) AS n FROM roots WHERE revoked=0 AND expires>?',s.clock())['n']==1
    assert await chat.evaluate("async()=>{let r=await fetch('/inspect',{headers:{Authorization:'Basic c3ludGhldGljOnN5bnRoZXRpYw=='}});let j=await r.json();return j.authorization}")==''
    assert await chat.evaluate("async()=>{await fetch('/set-cookie');let r=await fetch('/inspect');return (await r.json()).cookie}")=='fixture_app=preserved';assert next(x['value'] for x in await ctx.cookies(CHAT) if x['name']==MODE)=='1'
    assert await chat.evaluate("async()=>{let w=new WebSocket(location.origin.replace('https','wss')+'/ws');window.live=w;window.closedByGateway=false;w.onclose=()=>window.closedByGateway=true;return await new Promise((resolve,reject)=>{w.onopen=()=>{w.send('ongoing')};w.onmessage=e=>resolve(e.data);w.onerror=reject})}")=='echo:ongoing'
    # Simulate an older browser that accepts a nonpartitioned SameSite=None cookie.
    # This interception is ONLY for the negative test; primary real CHIPS flow above is untouched.
    unsupported=await b.new_context(ignore_https_errors=True);await unsupported.add_cookies([x for x in await ctx.cookies(LOGIN) if x['name'] in (ROOT,CSRF)]);up=await unsupported.new_page()
    async def simulate_unpartitioned(route):
     session=await unsupported.new_cdp_session(up);allc=(await session.send('Network.getAllCookies'))['cookies'];e=next(x for x in allc if x['name']==EMBED and x.get('partitionKey'));await unsupported.add_cookies([{'name':EMBED,'value':e['value'],'url':CHAT+'/','secure':True,'httpOnly':True,'sameSite':'None'}]);await route.continue_()
    await up.route('**/_sso/partition-check?*',simulate_unpartitioned);await up.goto(ENGINE+'/_sso/start?return=/');await up.get_by_role('heading',name='Embedded Chat unavailable').wait_for(timeout=20000);assert not (await up.title())=='Engine fixture';await unsupported.close();print('SIMULATED_UNPARTITIONED_BROWSER_REFUSED_BEFORE_ENGINE_PASS',flush=True)
    # callback replay (state already consumed) and unapproved Origin.
    assert callbacks
    replay=await page.request.get(callbacks[0]);assert replay.status==403
    await page.goto(ENGINE+'/_sso/logout');await page.get_by_role('button',name='Sign out all server pages').click();await page.get_by_text('Signed out of server sessions.',exact=False).wait_for();await chat.wait_for_function('window.closedByGateway===true',timeout=5000)
    assert await chat.evaluate("async()=>{let r=await fetch('/inspect');return r.status}")==401
    print('REAL_NGINX_CHROMIUM_NATIVE_BASIC_ONCE_AUTO_BOOTSTRAP_PARTITIONED_APP_API_WS_REPLAY_REVOKE_PASS',flush=True)
    # Legacy opt-out mode is explicit; site Basic fallback remains after cookie clear.
    await b.close()
   # If gateway is unavailable, marked request must fail closed, not reveal static.
   await g.stop();await asyncio.sleep(.1)
   async with ClientSession(cookie_jar=DummyCookieJar(),trust_env=False) as h:
    async with h.get(ENGINE+'/',ssl=False,headers={'Cookie':MODE+'=1'},allow_redirects=False) as r:assert r.status in (502,503,504)
    async with h.get(ENGINE+'/',ssl=False,allow_redirects=False) as r:assert r.status==401
   await reload(legacy)
   async with ClientSession(cookie_jar=DummyCookieJar(),trust_env=False) as h:
    for origin in (ENGINE,CHAT,RAW):
     async with h.get(origin+'/',ssl=False,allow_redirects=False) as r:assert r.status==401
     async with h.get(origin+'/',ssl=False,headers={'Authorization':BASIC},allow_redirects=False) as r:assert r.status==200
    async with h.get(ENGINE+'/_sso/start',ssl=False,allow_redirects=False) as r:assert r.status==401
   print('REAL_NGINX_VALIDATED_ROLLBACK_LEGACY_401_AND_AUTHENTICATED_ACCESS_PASS',flush=True)
  finally:
   if proc.returncode is None:proc.terminate();await proc.wait()
   if g.paths['engine'].exists():await g.stop()
   s.db.close();await runner.cleanup()
if __name__=='__main__':asyncio.run(main())
