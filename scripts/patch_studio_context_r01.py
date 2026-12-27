#!/usr/bin/env python3
"""Exact-marker-only UI bridge and project menu policy patch. No account authority changes."""
import argparse,hashlib
from pathlib import Path

def replace(s,a,b):
    count=s.count(a)
    if count!=1:raise ValueError(f"Expected one marker, got {count}: {a[:100]}")
    return s.replace(a,b,1)

def patch_runtime(s):
    # The trusted MessagePort is the account truth. Consume one normalized event
    # after updating bridge state, never infer auth from transport readiness.
    s=replace(s,'let se176AccountConnected=false,se176LocalRows=[],se176CloudRows=[],se176RefreshEpoch=0,se176PickerSignature=""','let se176AccountConnected=false,se176AccountPhase="pending",se176CloudListPhase="disconnected",se176LocalRows=[],se176CloudRows=[],se176RefreshEpoch=0,se176PickerSignature=""')
    s=replace(s,'const connected=payload?.authenticated===true&&!!payload.user;se176AccountConnected=connected;accountText.textContent=connected?summaryName(payload.user.name||"Google account"):"Google account not connected";const login=document.getElementById("seChatSignIn");if(login){login.hidden=connected;login.disabled=connected}',
      'const connected=payload?.authenticated===true&&!!payload.user&&typeof payload.user==="object";se176AccountConnected=connected;se176AccountPhase=connected?"connected":payload?.phase==="pending"?"pending":payload?.authenticated===false?"guest":"pending";se176CloudListPhase=connected?"pending":"disconnected";accountText.textContent=connected?summaryName(payload.user.name||"Google account"):se176AccountPhase==="guest"?"§E account link not active":"Checking account link…";const login=document.getElementById("seChatSignIn");if(login){login.hidden=connected;login.disabled=connected||se176AccountPhase!=="guest";if(!connected)login.textContent="Connect Google account"}')
    a='if(type==="account.status"){window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:payload.authenticated===true,user:payload.user||null}}));revoke("Account changed.");se176AccountState(payload);window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:payload?.authenticated===true&&!!payload?.user}}));setStatus(payload.authenticated?"Your Chat account is connected.":"Sign in to load your Chat history and save projects to your account.");se170AccountStatus(payload);if(payload.authenticated)void se176RefreshProjects();return}'
    b='if(type==="account.status"){revoke("Account changed.");se176AccountState(payload);const verified={authenticated:se176AccountConnected,user:se176AccountConnected?payload.user:null};window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:verified}));setStatus(se176AccountConnected?"Your Chat account is connected.":se176AccountPhase==="guest"?"§C is connected. Link your Google account to this §E session; your existing Google sign-in can be reused.":"Checking the account link…");se170AccountStatus(verified);if(se176AccountConnected&&window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.finished)void se176RefreshProjects();return}'
    s=replace(s,a,b)
    a='if(type==="account.logout"||payload.reason==="account-changed"){cloudRefs.clear();se176AccountState({authenticated:false});se170Invalidate();window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:false}}))}if(type==="account.logout"||payload.reason==="account-changed")window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:false,user:null}}));'
    b='if(type==="account.logout"||payload.reason==="account-changed"){cloudRefs.clear();se176AccountState({authenticated:false});se170Invalidate();window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:false,user:null}}))}'
    s=replace(s,a,b)
    s=replace(s,'frame.addEventListener("load",()=>{if(port){revoke("Chat reloaded.");port.close();port=null;ready=false}',
      'frame.addEventListener("load",()=>{if(port){revoke("Chat reloaded.");port.close();port=null;ready=false;se176AccountState({phase:"pending"});window.dispatchEvent(new CustomEvent("swrlz:account-assets",{detail:{authenticated:false,user:null}}))}')
    s=replace(s,'ready=true;setStatus("Chat connected. Sign in to use your account.");','ready=true;setStatus("§C connected. Checking the account link…");')
    s=replace(s,'button.textContent="Sign in with Google"}/* OVH_SHARED_ACCOUNT */','button.textContent="Connect Google account"}/* OVH_SHARED_ACCOUNT */')
    s=replace(s,'report("Complete Google sign-in, then Connect to §E. No code required.");','report("Use your existing Google account if available, then Connect to §E. Only sign in if the secure window requests it.");')
    s=replace(s,'setStatus("Choose “Sign in with Google” above to connect your account.");','setStatus("Choose “Connect Google account” above; the secure window can reuse an existing sign-in.");')
    s=replace(s,'if(!se176AccountConnected||!ready)return;try{const result=await se183CloudListCached',
      'if(!se176AccountConnected||!ready)return;se176CloudListPhase="pending";try{const result=await se183CloudListCached')
    s=replace(s,'se176CloudRows=Array.isArray(result.projects)?result.projects.filter(p=>p&&typeof p.id==="string"):[];se176PickerSignature=""',
      'if(!Array.isArray(result.projects))throw Error("Invalid account project list.");se176CloudRows=result.projects.filter(p=>p&&typeof p.id==="string");se176CloudListPhase="ready";se176PickerSignature=""')
    s=replace(s,'if(stamp!==se176RefreshEpoch)return;se176CloudRows=[];se176PickerSignature="";se176PaintPicker();setStatus("Account projects could not be listed.',
      'if(stamp!==se176RefreshEpoch)return;se176CloudRows=[];se176CloudListPhase="error";se176PickerSignature="";se176PaintPicker();setStatus("Account projects could not be listed.')
    s=replace(s,'connected:()=>se176AccountConnected===true,signIn:()=>signIn()','connected:()=>se176AccountConnected===true,status:()=>ready?se176AccountPhase:"pending",signIn:()=>signIn()')
    s=replace(s,'return{authenticated:se176AccountConnected===true,local:','return{authenticated:se176AccountConnected===true,cloudReady:se176CloudListPhase==="ready",local:')
    # Startup waits for actual account response, and separates a guest/unlinked
    # editor session from Google sign-in and separate Drive permission.
    s=replace(s,'epoch=0,listing=false,attempt=0;function read()','epoch=0,listing=null,attempt=0;function read()')
    s=replace(s,'if(ticket!==attempt||finished||account!=="pending")return;updateAccountStatus();offlineScreen(false);void list();note("§C account handshake is taking longer than expected. You can continue locally while it initializes.",true)',
      'if(ticket!==attempt||finished||account!=="pending")return;account="offline";++epoch;updateAccountStatus();offlineScreen(false);void list();note("Account check timed out. Retry or continue with on-device projects; no account data was assumed.",true)')
    a='function updateAccountStatus(){const label=$2("se476AccountLabel");if(label)label.textContent=account==="connected"?"Google account connected":account==="guest"?"§C connected · Sign in with Google to sync projects":account==="offline"?"§C offline · On-device projects available":"Checking Google account…";const login=$2("se476SignIn");if(login){login.hidden=account==="connected";login.disabled=account==="connected"}}'
    b='function updateAccountStatus(){const label=$2("se476AccountLabel"),help=$2("se476AccountHelp");if(label)label.textContent=account==="connected"?"Google account connected":account==="guest"?"§C connected · Account link not active":account==="offline"?"Account check unavailable":"Checking §C account link…";if(help)help.textContent=account==="connected"?"Account projects can sync. Google Drive access is separate in My Projects.":account==="guest"?"Already signed in to Google? Connect this §E session using the secure account window. Drive authorization is separate.":account==="offline"?"On-device projects remain available. Retry the account check without signing in again.":"Checking the existing account link before requesting any action.";const login=$2("se476SignIn");if(login){login.hidden=account==="connected";login.disabled=account==="connected"||account==="pending";login.textContent=account==="offline"?"Retry account check":account==="pending"?"Checking account…":"Connect Google account"}}'
    s=replace(s,a,b)
    a='async function list(){if(listing)return;listing=true;const token=++epoch;note("Syncing saved project names…");try{const api=accountAPI();const data=api?.list?await api.list():{local:[],cloud:[]};if(token!==epoch)return;rows=[...(Array.isArray(data.local)?data.local:[]).filter(x=>x?.id).map(x=>({...x,source:"local"})),...(account==="connected"&&Array.isArray(data.cloud)?data.cloud:[]).filter(x=>x?.id).map(x=>({...x,source:"cloud"}))];paint();note(account==="connected"?"Account and saved projects ready.":"On-device projects ready.")}catch(err){if(token===epoch){rows=rows.filter(x=>x.source==="local");paint();note("Account project sync unavailable. You can open locally.",true)}}finally{listing=false}}'
    b='async function list(){const token=epoch;if(listing?.token===token)return listing.task;const run=async()=>{note(account==="connected"?"Syncing saved project names…":"Loading on-device projects…");try{const api=accountAPI();const data=api?.list?await api.list():{local:[],cloud:[],cloudReady:false};if(token!==epoch)return false;rows=[...(Array.isArray(data.local)?data.local:[]).filter(x=>x?.id).map(x=>({...x,source:"local"})),...(account==="connected"&&data.authenticated===true&&data.cloudReady===true&&Array.isArray(data.cloud)?data.cloud:[]).filter(x=>x?.id).map(x=>({...x,source:"cloud"}))];paint();if(account==="connected"){if(data.authenticated!==true||data.cloudReady!==true){note("Google account linked; project sync unavailable. You can open locally.",true);return false}note("Account and saved projects ready.")}else if(account==="guest")note("Link your existing account or continue with on-device projects.");else if(account==="offline")note("Account check unavailable. Retry or continue locally.",true);else note("On-device projects ready; checking account link…");return true}catch(err){if(token===epoch){rows=rows.filter(x=>x.source==="local");paint();note("Account project sync unavailable. You can open locally.",true)}return false}};const task=run();listing={token,task};try{return await task}finally{if(listing?.task===task)listing=null}}'
    s=replace(s,a,b)
    s=replace(s,'async function signIn(){const api=accountAPI();if(!api?.ready?.()){note("Chat account connection is not ready. You can continue locally.",true);return}note("Complete Google sign-in in the secure account window.");api.signIn()}',
      'async function signIn(){const api=accountAPI();if(account==="offline"){retryConnection();return}if(account!=="guest"||!api?.ready?.()||api.status?.()!=="guest")return;note("Connect your existing account in the secure window; sign in only if required.");api.signIn()}')
    a='function onAccount(event){if(finished)return;const connected=event.detail?.authenticated===true;account=connected?"connected":"guest";++attempt;updateAccountStatus();offlineScreen(false);if(account==="connected"){void list().then(()=>{if(finished)return;const choice=defaults();if(choice)void openSelected(choice,true);else note("Signed in. Choose a project or enter your current workspace.")})}else{++epoch;rows=rows.filter(x=>x.source==="local");paint();void list();note("§C is connected. Sign in with Google or continue with local projects.")}}'
    b='function onAccount(){if(finished)return;const verified=accountAPI()?.status?.()||"pending";if(verified===account)return;account=verified;++attempt;const token=++epoch;updateAccountStatus();offlineScreen(false);if(account==="pending"){offlineDeadline(16e3);return}if(account==="connected"){void list().then(ok=>{if(finished||token!==epoch||account!=="connected")return;const choice=defaults();if(choice&&(choice.source==="local"||ok))void openSelected(choice,true);else if(ok)note("Account connected. Choose a project or enter your current workspace.")})}else{rows=rows.filter(x=>x.source==="local");paint();void list()}}'
    s=replace(s,a,b)
    s=replace(s,'offlineDeadline(16e3)}window.SWYRL_ENGINE_STARTUP_476=Object.freeze',
      'offlineDeadline(16e3);onAccount()}window.SWYRL_ENGINE_STARTUP_476=Object.freeze')
    # Project-neutral toolbar dispatcher. Menu provider is explicit capability,
    # not project name or a default game. Native configured menu levels win;
    # legacy compiled ARPG route is matched by existing schema/kind/zone data.
    a="q('ef628LaunchMenu').onclick=open;q('ef628HubMenu').onclick=open;q('ef628Exit').onclick=close;"
    b="""// SE-CONTEXT-R01: a generic toolbar action, resolved against the active project's authored capability.
 const projectMenus=Object.freeze([
  {id:'emberfall-arpg-v1/lanternreach',matches:p=>p?.kind===ef194.kind&&p?.arpg?.schema==='emberfall-arpg-v1'&&p.arpg.zone==='Lanternreach',activate:open}
 ]);
 function menuCapability(){
  if(seLevelsOwns()){
   const menus=[...seLevels.records.values()].filter(record=>record.role==='menu');
   const current=menus.find(x=>x.id===seLevels.active);
   if(current||menus.length===1)return {kind:'native-level',id:(current||menus[0]).id,reason:'Open the active project’s configured menu level'};
   if(menus.length>1)return {kind:null,reason:'Choose a menu level in this project first'};
  }
  const registered=projectMenus.find(provider=>provider.matches(currentProject));
  return registered?{kind:'registered',id:registered.id,reason:'Open the active project’s game menu'}:{kind:null,reason:'This project has no game menu configured'};
 }
 const menuButton=q('ef628LaunchMenu');
 function syncMenuAction(){
  const route=menuCapability();
  menuButton.disabled=!route.kind;
  menuButton.title=route.reason;
  menuButton.setAttribute('aria-label','Game Menu · '+route.reason);
  menuButton.dataset.menuCapability=route.kind||'none';
 }
 function openActiveProjectMenu(){
  const route=menuCapability();syncMenuAction();
  if(!route.kind){toast(route.reason);return false;}
  if(busy||playing||simulating||se183Loading.active||seLevels.playingMenu||efLanternreach.busy){toast('Stop the active session or wait for loading before opening the Game Menu.');return false;}
  if(route.kind==='native-level'){
   if(seLevels.active!==route.id&&!seLevelsSwitch(route.id))return false;
   return seLevelsPlayMenu();
  }
  // Resolve again at activation; never trust stale DOM or dispatch to another project.
  const registered=projectMenus.find(provider=>provider.id===route.id&&provider.matches(currentProject));
  if(!registered)return false;registered.activate();return true;
 }
 let menuSyncQueued=false;
 function queueMenuSync(){if(menuSyncQueued)return;menuSyncQueued=true;queueMicrotask(()=>{menuSyncQueued=false;syncMenuAction()})}
 const originalLevelsRefresh=seLevelsRefresh;
 seLevelsRefresh=function(...args){const result=originalLevelsRefresh.apply(this,args);queueMenuSync();return result};
 const originalProjectMeta=applyProjectMeta;
 applyProjectMeta=function(...args){const result=originalProjectMeta.apply(this,args);queueMenuSync();return result};
 window.addEventListener('swrlz:project-loaded',queueMenuSync);
 window.addEventListener('load',queueMenuSync,{once:true});
 new MutationObserver(queueMenuSync).observe(document.body,{attributes:true,attributeFilter:['data-project-kind']});
 menuButton.onclick=openActiveProjectMenu;
 // A separate explicitly selected Emberfall starter card remains a project
 // launch, never the active project's generic Game Menu action.
 q('ef628HubMenu').onclick=open;q('ef628Exit').onclick=close;queueMenuSync();
 window.SWYRL_ENGINE_GAME_MENU_CONTEXT=Object.freeze({inspect:()=>{const route=menuCapability();return {available:!!route.kind,kind:route.kind,id:route.id||null,reason:route.reason}}});"""
    s=replace(s,a,b)
    return s

def patch_html(s):
    s=replace(s,'<div class="se476-group" aria-label="Account sign in">','<div class="se476-group" aria-label="Account connection">')
    s=replace(s,'<span id="se476AccountLabel">Checking Google account…</span>\n   <button id="se476SignIn" type="button" class="se476-primary">Sign in with Google</button>',
      '<span id="se476AccountLabel" role="status">Checking §C account link…</span>\n   <p class="se476-note" id="se476AccountHelp">Checking the existing account link before requesting any action.</p>\n   <button id="se476SignIn" type="button" class="se476-primary" disabled>Checking account…</button>')
    s=replace(s,'<button id="ef628LaunchMenu" type="button" title="Open the Emberfall main menu">Game Menu</button>',
      '<button id="ef628LaunchMenu" type="button" disabled title="This project has no game menu configured">Game Menu</button>')
    s=replace(s,'html #se320GameHeader #se351GameQuickBar #ef628LaunchMenu{background:#60472e!important;border-color:#e1bd7a!important;color:#ffe7b9!important}',
      'html #se320GameHeader #se351GameQuickBar #ef628LaunchMenu{background:#60472e!important;border-color:#e1bd7a!important;color:#ffe7b9!important}\nhtml #se320GameHeader #se351GameQuickBar #ef628LaunchMenu:disabled{background:#252235!important;border-color:#4c4656!important;color:#aaa1b5!important;opacity:.75;cursor:not-allowed!important}')
    return s

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for name,fn in [('swrlz-engine-v11.552.js',patch_runtime),('index.html',patch_html),('modeler.html',patch_html)]:
        src=(a.source/name).read_bytes();out=fn(src.decode()).encode();(a.output/name).write_bytes(out)
        print(name,len(out),hashlib.sha256(out).hexdigest())
