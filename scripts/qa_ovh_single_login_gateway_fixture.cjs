// REVIEW FIXTURE ONLY: no real credentials, network, service, or production handler.
// exchange() is an in-process trusted app adapter. A real gateway must authenticate
// each app server at its backchannel; no backchannel transport is implemented here.
const assert=require('node:assert/strict'),crypto=require('node:crypto');
// Reserved .test hosts, same distinct host/port topology as canonical Engine and Chat.
const engine='https://engine.test:18443',chat='https://chat.test:18444',gateway='https://login.test:18445';
const apps={engine,chat},originFor=id=>apps[id], token=()=>crypto.randomBytes(24).toString('base64url');
let now=0, legacy=false, authenticated=0;
const challenges=new Map(), roots=new Map(), codes=new Map(), appSessions=new Map(), attempts=new Map();
const ttl={challenge:60,code:20,root:600,app:180};
function read(map,key){const x=map.get(key);return x&&x.until>now?x:null}
const cookie=(name,value,maxAge)=>`${name}=${value}; Secure; HttpOnly; SameSite=Lax; Path=/; Max-Age=${maxAge}`;
const getCookie=(h,n)=>Object.fromEntries((h||'').split('; ').map(x=>x.split('=')))[n];
const set=(map,key,data,age)=>map.set(key,{...data,until:now+age});
function reply(status,body='',headers={}){return {status,body,headers:{'cache-control':'no-store','referrer-policy':'no-referrer','content-type':'text/html',...headers}}}
const redirect=(location,header)=>reply(303,'',{location,...header});
const deny=()=>reply(403,'Denied');
const activeRoot=id=>read(roots,id);
const validState=(id,state)=>{const a=read(attempts,state);return a&&a.id===id?a:null};
function exchange({id,state,code}){const c=read(codes,code);if(!c||c.id!==id||c.state!==state||!activeRoot(c.root)||!validState(id,state))return null;codes.delete(code);attempts.delete(state);const session=token();set(appSessions,session,{id,root:c.root},ttl.app);return session;}
function route(url,method='GET',headers={},body=''){
 const u=new URL(url), p=u.pathname, q=u.searchParams, co=n=>getCookie(headers.cookie,n);const id=Object.keys(apps).find(id=>originFor(id)===u.origin);
 if(id){
  if(legacy)return reply(401,'Basic Auth required',{'www-authenticate':'Basic realm="Fixture existing Basic Auth"'});
  if(p==='/callback'){
   const state=q.get('state');if(co('__Host-review-attempt')!==state||!validState(id,state))return deny();
   const s=exchange({id,state,code:q.get('code')});if(!s)return deny();
   return redirect(u.origin+'/protected',{'set-cookie':cookie('__Host-review-app',s,ttl.app)});
  }
  if(p!=='/protected')return reply(404);
  const s=read(appSessions,co('__Host-review-app'));
  if(s?.id===id&&activeRoot(s.root))return reply(200,`<!doctype html><title>${id} protected</title><p>Authenticated fixture project</p>`);
  const state=token();set(attempts,state,{id},ttl.challenge);
  return redirect(`${gateway}/authorize?client=${id}&state=${state}&redirect_uri=${encodeURIComponent(u.origin+'/callback')}`,{'set-cookie':cookie('__Host-review-attempt',state,ttl.challenge)});
 }
 if(u.origin!==gateway)return deny();
 if(p==='/logout'&&method==='POST'){
  if(headers.origin!==gateway)return deny();const root=co('__Host-review-sso'),r=activeRoot(root);if(!r||new URLSearchParams(body).get('csrf')!==r.csrf)return deny();roots.delete(root);return reply(200,'Signed out',{'set-cookie':cookie('__Host-review-sso','',0)});
 }
 if(p==='/authenticate'&&method==='POST'){
  if(headers.origin!==gateway)return deny();const input=new URLSearchParams(body),challenge=co('__Host-review-login'),c=read(challenges,challenge);
  if(!c||input.get('csrf')!==c.csrf||!validState(c.id,c.state))return deny();
  challenges.delete(challenge);const root=token();set(roots,root,{csrf:token()},ttl.root);authenticated++;
  return redirect(`${gateway}/authorize?client=${c.id}&state=${c.state}&redirect_uri=${encodeURIComponent(originFor(c.id)+'/callback')}`,{'set-cookie':cookie('__Host-review-sso',root,ttl.root)});
 }
 if(p!=='/authorize'||method!=='GET')return deny();
 const app=q.get('client'),state=q.get('state');if(!originFor(app)||q.get('redirect_uri')!==originFor(app)+'/callback'||!validState(app,state))return deny();
 const root=co('__Host-review-sso');if(activeRoot(root)){
  const code=token();set(codes,code,{id:app,state,root},ttl.code);
  return redirect(`${originFor(app)}/callback?code=${code}&state=${state}`);
 }
 const challenge=token(),csrf=token();set(challenges,challenge,{id:app,state,csrf},ttl.challenge);
 return reply(200,`<!doctype html><title>Mock login</title><form action="/authenticate" method="POST"><input type="hidden" name="csrf" value="${csrf}"><button>Authenticate fixture identity</button></form>`,{'set-cookie':cookie('__Host-review-login',challenge,ttl.challenge)});
}
if(require.main===module)(async()=>{
 // Deterministic mock browser cookie jar: host-only storage, no real network. Not a browser compatibility test.
 const jars=new Map(), current=origin=>jars.get(origin)||new Map();
 function request(url,method='GET',body='',origin){const u=new URL(url),jar=current(u.origin);jars.set(u.origin,jar);const headers={cookie:[...jar.values()].map(c=>`${c.name}=${c.value}`).join('; '),origin};const result=route(url,method,headers,body);const raw=result.headers['set-cookie'];if(raw){const [pair,...attrs]=raw.split('; '),[name,value]=pair.split('=');const c={name,value,secure:attrs.includes('Secure'),httpOnly:attrs.includes('HttpOnly'),path:attrs.find(s=>s.startsWith('Path=')).slice(5),sameSite:attrs.find(s=>s.startsWith('SameSite=')).slice(9),domain:u.hostname};assert(name.startsWith('__Host-')&&c.secure&&c.httpOnly&&c.path==='/'&&!attrs.some(a=>a.startsWith('Domain=')));if(value)jar.set(name,c);else jar.delete(name);}return result;}
 function navigate(url){let result=request(url);for(let i=0;result.status===303&&i<10;i++)result=request(result.headers.location);return result;}
 const guest=navigate(engine+'/protected');assert.match(guest.body,/Mock login/);const csrf1=guest.body.match(/name="csrf" value="([^"]+)"/)[1];assert.equal(request(gateway+'/authenticate','POST','csrf='+csrf1,engine).status,403);assert.equal(request(gateway+'/authenticate','POST','csrf=wrong',gateway).status,403);const login=request(gateway+'/authenticate','POST','csrf='+csrf1,gateway);assert.equal(login.status,303);assert.match(navigate(login.headers.location).body,/engine protected/);assert.match(navigate(chat+'/protected').body,/chat protected/);assert.equal(authenticated,1);
 const ec=[...current(engine).values()],cc=[...current(chat).values()],gc=[...current(gateway).values()];assert(ec.some(c=>c.name==='__Host-review-app'));assert(cc.some(c=>c.name==='__Host-review-app'));assert(gc.some(c=>c.name==='__Host-review-sso'));assert(!ec.some(c=>c.name==='__Host-review-sso'));assert(!cc.some(c=>c.name==='__Host-review-sso'));assert(!gc.some(c=>c.name==='__Host-review-app'));assert.notEqual(ec.find(c=>c.name==='__Host-review-app').value,cc.find(c=>c.name==='__Host-review-app').value);assert([...ec,...cc,...gc].every(c=>c.secure&&c.httpOnly&&c.path==='/'&&c.sameSite==='Lax'&&!c.domain.startsWith('.')));
 const rootValue=gc.find(c=>c.name==='__Host-review-sso').value;assert(!guest.body.includes(rootValue));assert(!login.headers.location.includes(rootValue));assert(!navigate(engine+'/protected').body.includes(rootValue));
 const root=gc.find(c=>c.name==='__Host-review-sso').value;const rootCookie=`__Host-review-sso=${root}`;
 const a=(id='engine')=>{const r=route(originFor(id)+'/protected');const u=new URL(r.headers.location);return {state:u.searchParams.get('state'),authorize:u.href}};
 const first=a(), second=a('chat');const f=new URL(route(first.authorize,'GET',{cookie:rootCookie}).headers.location);const code=f.searchParams.get('code');assert.equal(exchange({id:'chat',state:first.state,code}),null);assert.equal(exchange({id:'engine',state:second.state,code}),null);assert.equal(route(engine+'/callback?code='+code+'&state='+first.state).status,403);assert(exchange({id:'engine',state:first.state,code}));assert.equal(exchange({id:'engine',state:first.state,code}),null);
 assert.equal(route(second.authorize.replace(encodeURIComponent(chat+'/callback'),encodeURIComponent('https://attacker.invalid/')), 'GET',{cookie:rootCookie}).status,403);
 const exp=a(), old=new URL(route(exp.authorize,'GET',{cookie:rootCookie}).headers.location);now+=21;assert.equal(exchange({id:'engine',state:exp.state,code:old.searchParams.get('code')}),null);
 const rev=a('chat'),revCode=new URL(route(rev.authorize,'GET',{cookie:rootCookie}).headers.location).searchParams.get('code');const csrf=roots.get(root).csrf;assert.equal(route(gateway+'/logout','POST',{origin:engine,cookie:rootCookie},'csrf='+csrf).status,403);assert.equal(route(gateway+'/logout','POST',{origin:gateway,cookie:rootCookie},'csrf=wrong').status,403);assert.equal(route(gateway+'/logout','POST',{origin:gateway,cookie:rootCookie},'csrf='+csrf).status,200);assert.equal(exchange({id:'chat',state:rev.state,code:revCode}),null);
 assert.match(navigate(engine+'/protected').body,/Mock login/);assert.equal(route(chat+'/protected','GET',{cookie:`__Host-review-app=${cc.find(c=>c.name==='__Host-review-app').value}`}).status,303);assert.equal(exchange({id:'engine',state:exp.state,code:old.searchParams.get('code')}),null);
 const e=a();now+=61;assert.equal(route(e.authorize,'GET',{cookie:rootCookie}).status,403);
 const newGuest=navigate(engine+'/protected');const csrf2=newGuest.body.match(/name="csrf" value="([^"]+)"/)[1];const newLogin=request(gateway+'/authenticate','POST','csrf='+csrf2,gateway);assert.match(navigate(newLogin.headers.location).body,/engine protected/);const secondRoot=current(gateway).get('__Host-review-sso').value;const secondApp=current(engine).get('__Host-review-app').value;now+=181;assert.equal(route(engine+'/protected','GET',{cookie:'__Host-review-app='+secondApp}).status,303);assert(activeRoot(secondRoot));assert.match(navigate(engine+'/protected').body,/engine protected/);now+=420;assert(!activeRoot(secondRoot));assert.match(navigate(engine+'/protected').body,/Mock login/);
 legacy=true;const rolled=route(engine+'/protected');assert.equal(rolled.status,401);assert.match(rolled.headers['www-authenticate'],/^Basic /);assert.equal(route(chat+'/protected').status,401);
 console.log('PASS deterministic mock top-level single login, host-only HttpOnly cookie attributes; server checks audience/state/callback, replay, expiry, CSRF, root revocation and rollback. No external requests or real credentials. Browser compatibility is unverified.');
})().catch(e=>{console.error(e);process.exitCode=1});
