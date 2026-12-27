"""Disposable Chromium CDP pipe worker; synthetic stage credentials only on stdin."""
import base64, fcntl, json, os, select, shutil, signal, subprocess, sys, tempfile, time
from urllib.parse import urlsplit

ENGINE='https://swrlz-engine.duckdns.org';CHAT='https://swrlz-chat.duckdns.org:8443';LOGIN='https://swrlz-login-stage.test'

def check(x,label):
 if not x:raise RuntimeError(label)

def high(fd):
 n=fcntl.fcntl(fd,fcntl.F_DUPFD_CLOEXEC,10);os.close(fd);return n

class Browser:
 def __init__(self,config,profile):
  self.c=config;self.pending={};self.sessions={};self.responses=[];self.buf=b'';self.seq=0;self.auth_count=0;self.page=None;self.child_errors=[]
  a,b=os.pipe();r,w=os.pipe();a,b,r,w=map(high,(a,b,r,w));os.dup2(a,3);os.dup2(w,4);os.close(a);os.close(w)
  flags=['--headless=new','--remote-debugging-pipe','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-quic','--force-webrtc-ip-handling-policy=disable_non_proxied_udp','--disable-component-update','--disable-sync','--disable-default-apps','--disable-dev-shm-usage','--disable-extensions','--disable-features=MediaRouter','--proxy-server=http://127.0.0.1:'+str(config['proxy_port']),'--proxy-bypass-list=<-loopback>','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--ignore-certificate-errors-spki-list='+config['spki'],'--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','about:blank']
  # Pure synthetic CI worker only; real owner worker never disables Chrome sandbox.
  if config.get('fixture'):flags.insert(0,'--no-sandbox')
  exe=config['chromium'];check(os.path.isabs(exe) and os.path.isfile(exe),'BROWSER_EXECUTABLE_MISSING')
  self.proc=subprocess.Popen([exe]+flags,pass_fds=(3,4),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  os.close(3);os.close(4);self.write=b;self.read=r
 def close(self):
  try:self.send('Browser.close')
  except Exception:pass
  try:self.proc.wait(timeout=3)
  except Exception:
   try:self.proc.terminate();self.proc.wait(timeout=3)
   except Exception:
    try:self.proc.kill()
    except ProcessLookupError:pass
  for f in (self.write,self.read):
   try:os.close(f)
   except OSError:pass
 def send(self,method,params=None,session=None):
  self.seq+=1;obj={'id':self.seq,'method':method,'params':params or {}}
  if session:obj['sessionId']=session
  b=json.dumps(obj,separators=(',',':')).encode()+b'\0';i=0
  while i<len(b):i+=os.write(self.write,b[i:])
  return self.seq
 def event(self,msg):
  m=msg.get('method');p=msg.get('params',{});sid=msg.get('sessionId')
  if m=='Fetch.requestPaused':self.send('Fetch.continueRequest',{'requestId':p['requestId']},sid)
  elif m=='Fetch.authRequired':
   source=p.get('authChallenge',{}).get('source')
   answer={'response':'CancelAuth'}
   if source=='Proxy':self.auth_count+=1;answer={'response':'ProvideCredentials','username':'stage-browser','password':self.c['proxy_password']}
   self.send('Fetch.continueWithAuth',{'requestId':p['requestId'],'authChallengeResponse':answer},sid)
  elif m=='Target.attachedToTarget':
   child=p['sessionId'];info=p['targetInfo'];self.sessions[child]=info.get('type','')
   for method,params in [('Page.enable',{}),('Runtime.enable',{}),('Network.enable',{}),('Fetch.enable',{'handleAuthRequests':True}),('Target.setAutoAttach',{'autoAttach':True,'waitForDebuggerOnStart':False,'flatten':True})]:self.send(method,params,child)
   if p.get('waitingForDebugger'):self.send('Runtime.runIfWaitingForDebugger',{},child)
  elif m=='Target.detachedFromTarget':self.sessions.pop(p.get('sessionId'),None)
  elif m=='Network.responseReceived':
   q=p.get('response',{});u=urlsplit(q.get('url',''));origin=u.scheme+'://'+u.netloc
   if origin in (ENGINE,CHAT,LOGIN):self.responses.append((origin,u.path,int(q.get('status',0))))
  elif m=='Runtime.exceptionThrown':self.child_errors.append(sid)
 def pump(self,timeout=.2):
  if self.proc.poll() is not None:raise RuntimeError('BROWSER_EXITED_SANDBOX_OR_STARTUP')
  rd,_,_=select.select([self.read],[],[],timeout)
  if not rd:return
  b=os.read(self.read,1048576)
  if not b:raise RuntimeError('BROWSER_PIPE_CLOSED')
  self.buf+=b
  while b'\0' in self.buf:
   raw,self.buf=self.buf.split(b'\0',1)
   if not raw:continue
   msg=json.loads(raw)
   if 'id' in msg:self.pending[msg['id']]=msg
   else:self.event(msg)
 def call(self,method,params=None,session=None,timeout=12):
  req=self.send(method,params,session);deadline=time.monotonic()+timeout
  while req not in self.pending and time.monotonic()<deadline:self.pump(min(.2,max(0,deadline-time.monotonic())))
  check(req in self.pending,'BROWSER_CDP_TIMEOUT');msg=self.pending.pop(req)
  if 'error' in msg:raise RuntimeError('BROWSER_CDP_COMMAND_REJECTED')
  return msg.get('result',{})
 def evaluate(self,expr,sid=None):
  r=self.call('Runtime.evaluate',{'expression':expr,'returnByValue':True,'awaitPromise':True},sid or self.page)
  if 'exceptionDetails' in r:raise RuntimeError('BROWSER_EVALUATION_REJECTED')
  return r.get('result',{}).get('value')
 def until(self,fn,label,seconds=25):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   try:
    x=fn()
    if x:return x
   except RuntimeError:pass
   self.pump(.15)
  raise RuntimeError(label)
 def navigate(self,url):self.call('Page.navigate',{'url':url},self.page)
 def init(self):
  self.call('Browser.getVersion');target=self.call('Target.createTarget',{'url':'about:blank'})['targetId'];self.page=self.call('Target.attachToTarget',{'targetId':target,'flatten':True})['sessionId']
  self.sessions[self.page]='page'
  for method,params in [('Page.enable',{}),('Runtime.enable',{}),('Network.enable',{}),('Fetch.enable',{'handleAuthRequests':True}),('Target.setAutoAttach',{'autoAttach':True,'waitForDebuggerOnStart':False,'flatten':True})]:self.call(method,params,self.page)
 def chat_frame(self):
  for sid,kind in list(self.sessions.items()):
   if sid==self.page or kind!='iframe':continue
   try:
    result=self.evaluate("({origin:location.origin,path:location.pathname,ready:document.readyState,broker:!!document.querySelector('script[src*="+json.dumps('/forge/embed-client.js')+"]')})",sid)
    if result and result['origin']==CHAT and result['path']=='/' and result['ready'] in ('interactive','complete') and result['broker']:return sid
   except Exception:pass
  return None


def run(config):
 with tempfile.TemporaryDirectory(prefix='swrlz-browser-profile-') as profile:
  b=Browser(config,profile)
  try:
   b.init();b.navigate(ENGINE+'/index.html');b.until(lambda:b.evaluate("location.origin==="+json.dumps(LOGIN)+" && !!document.querySelector('input[name=password]')"),'STAGE_LOGIN_FORM_NOT_REACHED')
   expr="(()=>{document.querySelector('[name=username]').value='stage-probe'; document.querySelector('[name=password]').value="+json.dumps(config['password'])+";document.querySelector('form').requestSubmit();return true})()"
   b.evaluate(expr);b.until(lambda:b.evaluate('location.origin==='+json.dumps(ENGINE)+' && location.pathname==="/index.html"'),'CANONICAL_ENGINE_LOGIN_HANDOFF_FAILED')
   # Engine was authorized once. Use the separate gateway-origin bridge page; no
   # sealed Engine byte changes and no actual Google input or application mutation.
   b.navigate(ENGINE+'/_sso/embed-demo');b.until(lambda:b.evaluate('!!document.querySelector("button")'),'EMBED_LAUNCHER_MISSING');b.evaluate('document.querySelector("button").click();true');b.until(b.chat_frame,'CANONICAL_EMBED_FRAME_NOT_READY')
   b.navigate(ENGINE+'/index.html');
   def guest():
    r=b.evaluate("(()=>{const x=window.SWYRL_ENGINE_STARTUP_476?.inspect?.();const btn=document.getElementById('se476SignIn');const frame=document.getElementById('seChatFrame');return {guest:x?.account==='guest',button:btn?.textContent?.trim(),frame:frame?.src?.startsWith('https://swrlz-chat.duckdns.org:8443/')}})()")
    return r if r and r.get('guest') and r.get('button')=='Connect Google account' and r.get('frame') else None
   b.until(guest,'CANONICAL_ENGINE_GUEST_UI_NOT_READY',45);sid=b.until(b.chat_frame,'CANONICAL_ENGINE_CHAT_IFRAME_NOT_READY',25)
   # Same-origin app-layer capability state; no account credentials in this profile.
   result=b.evaluate("(async()=>{const a=await fetch('/api/account/status');const j=await a.json();const m=await fetch('/api/account/me');return {status:a.status,durable:!!j.durable,authority:j.authority==='encrypted-postgres-google-account-chat',googleConfigured:!!j.googleClientId,me:m.status}})()",sid)
   check(result=={'status':200,'durable':True,'authority':True,'googleConfigured':True,'me':401},'CANONICAL_CHAT_APP_AUTH_STATE_UNEXPECTED')
   check(any(o==CHAT and p=='/forge/embed-client.js' and s==200 for o,p,s in b.responses),'CANONICAL_BROKER_JS_NOT_SERVED')
   cookies=b.call('Storage.getCookies').get('cookies',[]);scope=[{k:x.get(k) for k in ('name','domain','secure','httpOnly','partitionKey')} for x in cookies if x.get('name','').startswith('__Host-stage-')]
   em=[x for x in scope if x['name']=='__Host-stage-embed'];check(len(em)==1 and em[0]['secure'] and em[0]['httpOnly'] and em[0]['partitionKey'],'CANONICAL_EMBED_PARTITION_SCOPE_MISSING')
   check(not any(x['name']=='__Host-stage-app' and x['domain']=='swrlz-chat.duckdns.org' for x in scope),'UNEXPECTED_TOP_LEVEL_CHAT_SESSION')
   check(not b.child_errors,'CANONICAL_FRONTEND_UNHANDLED_ERRORS')
   # Browser never sees app/session token values in the receipt. Confirm first-party
   # application account guest state again, and root-level synthetic login count once.
   print(json.dumps({'canonical_browser_engine_guest':True,'canonical_chat_frame_broker':True,'canonical_chat_app_auth_401':True,'canonical_partitioned_embed':True,'top_level_chat_session_absent':True,'proxy_auth_challenges':b.auth_count,'browser_page_errors_observed':len(b.child_errors)}),flush=True)
  finally:b.close()

if __name__=='__main__':
 def stop(*_):raise SystemExit(1)
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:run(json.load(sys.stdin))
 except Exception as e:print('CANONICAL_BROWSER_STOP: '+(str(e) if isinstance(e,RuntimeError) and str(e).isupper() else type(e).__name__),flush=True);raise SystemExit(1)
