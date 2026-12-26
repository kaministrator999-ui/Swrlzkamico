"""Add a dedicated Emberfall launch menu without replacing editor/library flows."""
import sys, shutil, hashlib
from pathlib import Path

SRC, OUT = map(Path, sys.argv[1:3])
MODULE = 'swrlz-engine-v11.552.js'

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected exactly one anchor: {old[:160]!r}, found {text.count(old)}')
    return text.replace(old, new, 1)

STYLE = r"""<style id="ef628GameMenuStyle">
#ef628LaunchMenu,#ef628HubMenu{background:linear-gradient(135deg,#382947,#162337)!important;border:1px solid #bd965f!important;color:#ffebc5!important;min-height:44px;border-radius:9px;font-weight:800}
#ef628HubCard{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:14px;border:1px solid #9c8053;border-radius:12px;background:linear-gradient(120deg,#282033,#152633);color:#f4e1bb}
#ef628HubCard strong,#ef628HubCard small{display:block}#ef628HubCard strong{color:#f6d69b;font-size:17px}#ef628HubCard small{margin-top:4px;font-size:12px;color:#cbd3dc}
#ef628HubMenu{padding:8px 15px}
#ef628GameMenu{box-sizing:border-box;position:fixed;inset:0;margin:0;width:100%;height:100%;max-width:none;max-height:none;padding:clamp(13px,3vw,40px);overflow:auto;border:0;color:#f8efde;background:radial-gradient(ellipse at 50% 12%,#72554655 0,transparent 42%),radial-gradient(ellipse at 0 84%,#3d315e70 0,transparent 55%),radial-gradient(ellipse at 100% 85%,#723c254d 0,transparent 60%),linear-gradient(155deg,#111927,#0a111a 62%,#160e17);font:500 14px/1.5 system-ui,sans-serif}
#ef628GameMenu::backdrop{background:#080d12}
#ef628GameMenu *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
#ef628GameMenu [hidden]{display:none!important}
#ef628GameMenu .ef628-frame{position:relative;width:min(100%,940px);margin:auto;min-height:calc(100dvh - 2 * clamp(13px,3vw,40px));padding:clamp(14px,3vw,32px);display:flex;flex-direction:column;gap:20px;border:1px solid #a7804d7d;box-shadow:inset 0 0 0 4px #0d131e55,0 20px 80px #0007;border-radius:18px}
#ef628GameMenu .ef628-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
#ef628GameMenu .ef628-brand{font-size:11px;letter-spacing:3px;font-weight:800;color:#d4b17b}
#ef628GameMenu button{font:750 14px/1.3 system-ui,sans-serif;min-height:46px;border-radius:8px;border:1px solid #796a61;background:#242b3a;color:#f6e5c9;padding:10px 17px;cursor:pointer;touch-action:manipulation}
#ef628GameMenu button:disabled{opacity:.43;cursor:default}
#ef628GameMenu button:focus-visible,#ef628GameMenu input:focus-visible{outline:3px solid #f0c675;outline-offset:3px}
#ef628GameMenu .ef628-primary{background:linear-gradient(145deg,#f0d095,#c18b4f);color:#211a21;border-color:#ffd994;box-shadow:0 4px 18px #b5804233}
#ef628GameMenu .ef628-primary:not(:disabled):hover{background:linear-gradient(145deg,#ffe6b7,#e0a564)}
#ef628GameMenu .ef628-front{flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:16px;padding:clamp(12px,4vw,40px) 0}
#ef628GameMenu .ef628-seal{width:min(33vw,138px);height:auto;filter:drop-shadow(0 0 22px #e3ae5a50);color:#edb970}
#ef628GameMenu h1,#ef628GameMenu h2,#ef628GameMenu h3,#ef628GameMenu p{margin:0}
#ef628GameMenu h1{font:700 clamp(34px,9vw,90px)/.98 Georgia,serif;letter-spacing:clamp(2px,1vw,10px);color:#f9dfab;text-shadow:0 2px 15px #e2aa5345;overflow-wrap:anywhere}
#ef628GameMenu h2{font:600 clamp(26px,5vw,40px)/1.1 Georgia,serif;color:#ffe3af}
#ef628GameMenu h3{font:700 18px/1.3 Georgia,serif;color:#f6d59a}
#ef628GameMenu .ef628-eyebrow{font-weight:800;color:#c8ad82;letter-spacing:3px;text-transform:uppercase;font-size:11px}
#ef628GameMenu .ef628-front p{color:#c9d2e0;max-width:430px;font-size:14px}
#ef628SinglePlayer{margin:14px 0 5px;width:min(100%,320px);font-size:18px!important;min-height:56px!important}
#ef628GameMenu .ef628-content{display:grid;gap:17px;min-width:0}
#ef628GameMenu .ef628-split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}#ef628GameMenu .ef628-split:has(#ef628Creation[hidden]){grid-template-columns:minmax(0,1fr)}
#ef628GameMenu .ef628-section{min-width:0;border:1px solid #6f614d;border-radius:12px;padding:15px;background:#111b28cc;display:grid;align-content:start;gap:12px}
#ef628GameMenu .ef628-list{display:grid;gap:8px;max-height:min(32vh,300px);overflow-y:auto;padding:2px}
#ef628GameMenu .ef628-row{text-align:left;display:grid;gap:3px;width:100%;min-width:0;overflow-wrap:anywhere}
#ef628GameMenu .ef628-row small{font-weight:550;color:#d0b889}
#ef628GameMenu .ef628-row[aria-pressed=true],#ef628GameMenu .ef628-class:has(input:checked){border-color:#eac27c;background:linear-gradient(135deg,#473348,#282c3b);box-shadow:inset 0 0 0 1px #eaca8233}
#ef628GameMenu .ef628-class{display:flex;align-items:center;gap:12px;padding:10px;border:1px solid #776a61;border-radius:9px;cursor:pointer;background:#222c3c;min-height:70px}
#ef628GameMenu .ef628-class svg{flex:none;width:48px;height:48px;color:#b5a0f8}
#ef628GameMenu .ef628-class.ef628-dragon svg{color:#f1aa66}
#ef628GameMenu .ef628-class input{accent-color:#e6bd78;width:18px;height:18px;flex:none}
#ef628GameMenu .ef628-class span{display:grid;gap:2px;color:#fff0d3;min-width:0}
#ef628GameMenu .ef628-class span small{color:#c0c4d2;font-size:12px}
#ef628GameMenu label.ef628-name{display:grid;gap:4px;color:#d6c8b2}
#ef628GameMenu #ef628Name{width:100%;min-height:48px;border:1px solid #716751;border-radius:8px;padding:9px 12px;background:#0c1420;color:#fff4dc;font:600 16px system-ui,sans-serif}
#ef628GameMenu .ef628-bottom{margin-top:auto;display:flex;align-items:center;gap:14px;justify-content:space-between;flex-wrap:wrap}
#ef628GameMenu .ef628-bottom label{display:flex;align-items:center;gap:8px;color:#d4c5af;min-height:44px}
#ef628GameMenu .ef628-bottom input{width:18px;height:18px;accent-color:#e6bd78}
#ef628GameMenu #ef628StartGame{min-width:min(100%,185px)}
#ef628GameMenu .ef628-note{font-size:12px;color:#c9c2c5}
#ef628MenuStatus{min-height:22px;color:#eed09b;overflow-wrap:anywhere}
#ef628MenuStatus[data-error=true]{color:#ffbfaa}
#ef628GameMenu .ef628-footer{font-size:10px;letter-spacing:1.6px;color:#978d87;text-align:center;border-top:1px solid #7a65484d;padding-top:12px;text-transform:uppercase}

/* Only a menu-launched game gets a clean presentation. Normal editor Play,
   all modeler tools, editor project save/reopen, and VR controls are unchanged. */
html #se320GameHeader #se351GameQuickBar{grid-template-columns:repeat(6,minmax(0,1fr))}
@media(min-width:700px){html #se320GameHeader #se351GameQuickBar{grid-template-columns:repeat(6,minmax(88px,156px))}}
html #se320GameHeader #se351GameQuickBar #ef628LaunchMenu{background:#60472e!important;border-color:#e1bd7a!important;color:#ffe7b9!important}
html .app.runtime-play #ef628LaunchMenu,html .app.runtime-sim #ef628LaunchMenu{display:none!important}
html body.ef628-game-session #app{position:fixed!important;inset:0!important;width:100%!important;height:100dvh!important;min-height:0!important;padding:0!important;display:grid!important;grid-template-rows:minmax(0,1fr)!important;grid-template-columns:minmax(0,1fr)!important}
html body.ef628-game-session #app>.workspace{grid-row:1!important;grid-column:1!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:minmax(0,1fr)!important;position:relative!important;min-height:0!important;min-width:0!important}
html body.ef628-game-session #app>.workspace>.viewport-wrap{grid-row:1!important;grid-column:1!important;position:absolute!important;inset:0!important;min-width:0!important;min-height:0!important}
html body.ef628-game-session :is(#app>.topbar,#app>.status,#se320GameHeader,#engineMenubar,#engineStatsPill,#runtimeDiag,#seGlobalWheelCrown,#seStudioToolLaunch,#swWheelyLaunch,#swWheely,#seStudioToolWheel,#seChatToggle,#seChatAccountPanel,#firstPersonHud,#playBanner,#st141LevelBar,.zone-menu-button,.engine-command-deck,.mobile-engine-trigger,.workspace-launcher,.perf-overlay,.build-stamp,.viewport-toolbar,.badgeBox,.mobile-tabs,.help){display:none!important;pointer-events:none!important}
html body.ef628-game-session #ef194Hud :is(.ef194-actions,.ef194-side,.ef194-tip,#ef194Stats){display:none!important;pointer-events:none!important}
html body.ef628-game-session #ef194Hud .ef194-top{left:10px;right:106px;top:10px;max-width:570px}
html body.ef628-game-session #ef194Hud .ef194-heading{min-width:90px}
html body.ef628-game-session #ef194Hud #ef194MoveStick{bottom:22px!important;left:20px!important}
#ef628ReturnMenu{display:none}
html body.ef628-game-session #ef194Hud #ef628ReturnMenu{display:block;position:absolute;top:10px;right:10px;z-index:7;min-width:86px;min-height:48px;border:1px solid #d6ad68;border-radius:12px;background:#192332ea;color:#ffe5b5;font:750 14px/1.15 system-ui,sans-serif;pointer-events:auto;touch-action:manipulation;padding:7px 12px}
html body.ef628-game-session #ef194Hud #ef628ReturnMenu:focus-visible{outline:3px solid #f2cb82;outline-offset:2px}
@media(max-width:700px){html body.ef628-game-session #ef194Hud .ef194-top{gap:6px;align-items:start;flex-direction:column;right:106px;padding:8px 10px}html body.ef628-game-session #ef194Hud .ef194-bars{width:100%;min-width:0}html body.ef628-game-session #ef194Hud .ef194-overview{width:100%;min-width:0;max-width:none}}

#ef194Hud #ef628HeroDisplay{font-size:10px;letter-spacing:0;color:#eccf9d;max-width:160px;overflow-wrap:anywhere;white-space:normal}
@media(max-width:700px){#ef628GameMenu .ef628-split{grid-template-columns:1fr}#ef628GameMenu .ef628-frame{gap:14px}#ef628GameMenu .ef628-list{max-height:25vh}#ef628GameMenu .ef628-section{padding:12px}#ef628GameMenu .ef628-bottom{align-items:stretch;display:grid;grid-template-columns:minmax(0,1fr)}#ef628GameMenu #ef628StartGame{width:100%;max-width:none!important}#ef628GameMenu .ef628-top{gap:6px}#ef628GameMenu .ef628-brand{font-size:10px}}
</style>"""
CARD = r"""<section id="ef628HubCard" aria-label="Emberfall game"><div><strong>Emberfall · Game Menu</strong><small>Create your character and enter Lanternreach in Single Player.</small></div><button id="ef628HubMenu" type="button">Open Game Menu</button></section>"""
DIALOG = r"""<dialog id="ef628GameMenu" aria-labelledby="ef628MenuTitle">
<div class="ef628-frame">
<header class="ef628-top"><span class="ef628-brand">§WYRL§ ORIGINAL GAME</span><button id="ef628Exit" type="button">Return to editor</button></header>
<div id="ef628Main" class="ef628-front">
<svg class="ef628-seal" viewBox="0 0 128 128" fill="none" aria-hidden="true"><circle cx="64" cy="64" r="59" stroke="currentColor" stroke-width="1.3"/><path d="M64 9 75 39 109 32 88 60 113 83 80 87 64 119 48 87 15 83 40 60 19 32 53 39Z" stroke="currentColor" opacity=".65"/><path d="M67 23c-13 22 8 27 8 41 0 5-3 10-8 13 2-11-9-15-13-26-3 14-19 22-19 36 0 14 13 26 29 26s30-12 30-28c0-22-22-30-27-62Z" fill="currentColor" opacity=".8"/><path d="M64 75c-2 13-10 13-10 23 0 7 4 11 10 11 7 0 11-5 11-12 0-8-7-12-11-22Z" fill="#472d2d"/></svg>
<span class="ef628-eyebrow">Act I · Lanternreach</span><h1 id="ef628MenuTitle">EMBERFALL</h1><p>Enter the lantern-lit town and begin your adventure.</p><button class="ef628-primary" id="ef628SinglePlayer" type="button">Single Player</button>
</div>
<section id="ef628Select" class="ef628-content" aria-labelledby="ef628SelectTitle" hidden>
<div><span class="ef628-eyebrow">Single Player</span><h2 id="ef628SelectTitle">Character Select</h2><p class="ef628-note">Create a hero, select your character and begin in Lanternreach.</p></div>
<div class="ef628-split">
<section class="ef628-section"><h3>Your characters</h3><div id="ef628Profiles" class="ef628-list" aria-label="Saved characters"></div><p class="ef628-note" id="ef628ProfileNote">Characters are saved in this browser. Game progress is not saved by this roster.</p><button id="ef628NewCharacter" type="button" aria-controls="ef628Creation" aria-expanded="true">+ Create Character</button><button id="ef628Back" type="button">Back to main menu</button></section>
<section class="ef628-section" id="ef628Creation"><h3>Create Character</h3><form id="ef628CreateForm">
<label class="ef628-class"><input type="radio" name="ef628HeroClass" value="nyx" checked><svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="24" cy="24" r="21" stroke="currentColor" opacity=".5"/><path d="m8 8 20 28 5 3-2-6L12 5Zm32 0L20 36l-5 3 2-6L36 5Z" fill="currentColor"/><path d="m12 31 7-5M36 31l-7-5" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg><span><b>Nyx</b><small>Void Duelist · agile assassin</small></span></label>
<label class="ef628-class ef628-dragon"><input type="radio" name="ef628HeroClass" value="aeloria"><svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="24" cy="24" r="21" stroke="currentColor" opacity=".5"/><path d="M10 6c1 12 5 15 11 16L16 13l8 7 8-7-5 9c6-1 10-4 11-16 5 10-1 23-7 27l-7 10-7-10C11 29 5 16 10 6Z" fill="currentColor"/><path d="m19 28 5 3 5-3" stroke="#292131" stroke-width="3"/></svg><span><b>Aeloria</b><small>Emberdrake · dragon regalia</small></span></label>
<label class="ef628-name" for="ef628Name">Character name<input id="ef628Name" type="text" maxlength="24" autocomplete="off" spellcheck="false" placeholder="Name your hero" required></label>
<button id="ef628Create" type="submit">Create Character</button>
</form></section>
</div>
</section>
<p id="ef628MenuStatus" role="status" aria-live="polite"></p>
<footer id="ef628SelectFooter" class="ef628-bottom" hidden><label><input id="ef628B09" type="checkbox">Use classic B09 town</label><button id="ef628StartGame" class="ef628-primary" type="button" disabled>Start Game</button></footer>
<footer class="ef628-footer">Lanternreach · Single-player exploration preview</footer>
</div>
</dialog>"""
STYLE = STYLE.replace('#ef628GameMenu label.ef628-name', '#ef628CreateForm{display:grid;gap:10px}#ef628GameMenu label.ef628-name')
CODE = r"""
/* SE628: dedicated Emberfall single-player menu, local profiles, native starter launch. */
(function ef628GameMenu(){
 const key='swyrl.emberfall.character-roster.v1',maxProfiles=12,maxRaw=16000;
 const heroLabels=Object.freeze({nyx:'Nyx · Void Duelist',aeloria:'Aeloria · Emberdrake'});
 const q=id=>document.getElementById(id), dialog=q('ef628GameMenu'), form=q('ef628CreateForm');
 if(!dialog||!form)return;
 let profiles=[],selected=null,busy=false,storageOK=true,screen='main',priorFocus=null;
 const validName=value=>typeof value==='string'&&value===value.trim()&&value.length>=1&&value.length<=24&&/^[\p{L}\p{N}][\p{L}\p{N} '\-]*$/u.test(value);
 const validProfile=p=>!!p&&Object.keys(p).length===3&&typeof p.id==='string'&&/^ef-[a-z0-9-]{8,80}$/i.test(p.id)&&Object.hasOwn(heroLabels,p.hero)&&validName(p.name);
 const validData=v=>!!v&&v.schema==='emberfall-character-roster-v1'&&Array.isArray(v.profiles)&&v.profiles.length<=maxProfiles&&v.profiles.every(validProfile)&&new Set(v.profiles.map(p=>p.id)).size===v.profiles.length&&new Set(v.profiles.map(p=>p.name.toLocaleLowerCase())).size===v.profiles.length&&(v.selected===null||v.profiles.some(p=>p.id===v.selected));
 function status(text='',error=false){q('ef628MenuStatus').textContent=text;q('ef628MenuStatus').dataset.error=String(error)}
 function read(){
  try{const raw=localStorage.getItem(key);const data=raw===null?{schema:'emberfall-character-roster-v1',profiles:[],selected:null}:raw.length<=maxRaw?JSON.parse(raw):null;
   if(!validData(data))throw Error('Invalid character roster');
   profiles=data.profiles;selected=data.selected;storageOK=true;return true;
  }catch(_error){profiles=[];selected=null;storageOK=false;status('Character storage is unavailable or could not be read. Existing data has not been replaced.',true);return false;}
 }
 function write(next,choice){
  const v={schema:'emberfall-character-roster-v1',profiles:next,selected:choice};
  if(!validData(v))return false;
  try{const raw=JSON.stringify(v);if(raw.length>maxRaw)throw Error('Roster too large');localStorage.setItem(key,raw);profiles=next;selected=choice;return true}
  catch(_error){status('Character storage could not be saved. No character was created or changed.',true);return false}
 }
 function render(){
  const list=q('ef628Profiles');list.replaceChildren();
  if(!profiles.length){const hint=document.createElement('p');hint.className='ef628-note';hint.textContent=storageOK?'No characters yet. Create your first hero.':'Character data unavailable.';list.append(hint);}
  for(const p of profiles){const b=document.createElement('button');b.type='button';b.className='ef628-row';b.dataset.profile=p.id;b.setAttribute('aria-pressed',String(p.id===selected));b.disabled=busy;
   const name=document.createElement('b'),role=document.createElement('small');name.textContent=p.name;role.textContent=heroLabels[p.hero];b.append(name,role);
   b.onclick=()=>{if(busy||!read())return render();if(!profiles.some(x=>x.id===p.id))return render();if(write(profiles,p.id)){status(p.name+' selected.');render();list.querySelector('[aria-pressed=true]')?.focus()}};
   list.append(b);
  }
  q('ef628StartGame').disabled=busy||!storageOK||!profiles.some(p=>p.id===selected);
  q('ef628Create').disabled=busy||!storageOK||profiles.length>=maxProfiles;
  for(const n of form.querySelectorAll('input'))n.disabled=busy||!storageOK;
  for(const id of ['ef628Exit','ef628Back','ef628SinglePlayer','ef628B09','ef628NewCharacter'])q(id).disabled=busy;
 }
 function creation(open){
  q('ef628Creation').hidden=!open;q('ef628NewCharacter').setAttribute('aria-expanded',String(open));
  q('ef628NewCharacter').textContent=open?'Close creation':'+ Create Character';
 }
 function show(which){
  screen=which;dialog.setAttribute('aria-labelledby',which==='select'?'ef628SelectTitle':'ef628MenuTitle');dialog.scrollTop=0;q('ef628Main').hidden=which!=='main';q('ef628Select').hidden=which!=='select';q('ef628SelectFooter').hidden=which!=='select';
  if(which==='select'){if(read())status('');creation(profiles.length===0||!matchMedia('(max-width:700px)').matches);render();(q('ef628Profiles').querySelector('[aria-pressed=true]')||form.querySelector('input:checked'))?.focus()}
  else{status('');q('ef628SinglePlayer').focus()}
 }
 function close(){
  if(busy)return;
  dialog.close();if(priorFocus?.isConnected&&priorFocus.getClientRects().length)priorFocus.focus();else if(q('ef628LaunchMenu')?.getClientRects().length)q('ef628LaunchMenu').focus();
 }
 function clearPresentation(){
  if(!document.body.classList.contains('ef628-game-session'))return;
  document.body.classList.remove('ef628-game-session');window.dispatchEvent(new Event('resize'));
 }
 function showPresentation(){
  const hud=q('ef194Hud');if(!hud)return;
  let back=q('ef628ReturnMenu');
  if(!back){
   back=document.createElement('button');back.id='ef628ReturnMenu';back.type='button';back.textContent='Menu';back.setAttribute('aria-label','Return to character select');hud.append(back);
   back.onclick=()=>{if(!document.body.classList.contains('ef628-game-session'))return;stopSession();clearPresentation();open();show('select')};
  }
  document.body.classList.add('ef628-game-session');window.dispatchEvent(new Event('resize'));
 }
 // Clear the game-only presentation if the user stops via an existing
 // editor shortcut or another legitimate native stop entry point.
 new MutationObserver(()=>{if(!playing||!q('app').classList.contains('runtime-play'))clearPresentation()}).observe(q('app'),{attributes:true,attributeFilter:['class']});
 function open(){
  if(busy||playing||simulating||se183Loading.active||seLevels.playingMenu){toast('Stop the active session or wait for loading before opening the Game Menu.');return;}
  if(dialog.open)return;priorFocus=document.activeElement;
  dialog.showModal();show('main');
 }
 q('ef628LaunchMenu').onclick=open;q('ef628HubMenu').onclick=open;q('ef628Exit').onclick=close;
 q('ef628SinglePlayer').onclick=()=>show('select');q('ef628Back').onclick=()=>show('main');q('ef628NewCharacter').onclick=()=>{const opening=q('ef628Creation').hidden;creation(opening);if(opening)form.querySelector('input:checked')?.focus();else q('ef628NewCharacter').focus()};
 dialog.addEventListener('cancel',event=>{event.preventDefault();if(!busy)screen==='select'?show('main'):close()});
 // The engine has document-level movement/hotkeys; do not let editing a profile
 // trigger those handlers. Escape is left to the dialog's native cancel event.
 for(const type of ['keydown','keyup','pointerdown','pointerup','click'])dialog.addEventListener(type,event=>event.stopPropagation());
 form.addEventListener('submit',event=>{
  event.preventDefault();if(busy||!read())return render();
  const raw=q('ef628Name').value,name=raw.trim(),hero=form.querySelector('input[name=ef628HeroClass]:checked')?.value;
  if(!validName(name)){status('Enter a name using 1–24 letters, numbers, spaces, hyphens or apostrophes.',true);return}
  if(!Object.hasOwn(heroLabels,hero)){status('Choose a hero class.',true);return}
  if(profiles.length>=maxProfiles){status('This browser roster already has 12 characters.',true);return}
  if(profiles.some(p=>p.name.toLocaleLowerCase()===name.toLocaleLowerCase())){status('That character name already exists.',true);return}
  const p={id:'ef-'+(crypto.randomUUID?.()||Date.now().toString(36)+'-'+Math.random().toString(36).slice(2)),hero,name};
  if(write([...profiles,p],p.id)){q('ef628Name').value='';status(name+' created and selected.');if(matchMedia('(max-width:700px)').matches)creation(false);render();q('ef628StartGame').focus()}
 });
 q('ef628StartGame').onclick=async()=>{
  if(busy||!read())return render();const selectedProfile=profiles.find(p=>p.id===selected);if(!selectedProfile||playing||simulating||se183Loading.active||seLevels.playingMenu){status('Select a character and stop any active editor session first.',true);return}
  const map=q('ef628B09').checked?'b09':'b11',nyx=selectedProfile.hero==='nyx';
  const template=map==='b09'?(nyx?efLanternreach.nyxId:efLanternreach.aeloriaId):(nyx?efLanternreach.nyxB11Id:efLanternreach.aeloriaB11Id);
  const hub=q('projectHub'),previousHub=hub.classList.contains('show'),previous=currentProject;
  busy=true;status('Preparing '+selectedProfile.name+' · verifying Lanternreach assets…');render();hub.classList.add('show');
  let timer=setInterval(()=>{const progress=q('se183LoadDetail')?.textContent;if(progress&&se183Loading.active)status('Loading '+selectedProfile.name+' · '+progress)},400);
  try{
   const result=await se183OpenStarter(template,'Emberfall · '+heroLabels[selectedProfile.hero]+' · '+map.toUpperCase());
   if(!result){if(!previousHub)hub.classList.remove('show');status('Could not start. Your character is saved. Connect authorized Drive in Projects if needed, then retry.',true);return}
   if(currentProject?.arpg?.playableHero!==selectedProfile.hero||efLanternreach.prepared?.variant!==selectedProfile.hero+'-'+map||currentProject===previous)throw Error('The requested hero or town did not load.');
   // Only change metadata in the successfully prepared new scene. No saved
   // project is mutated or overwritten; the normal native Save flow still applies.
   currentProject.arpg={...currentProject.arpg,characterProfile:{...selectedProfile}};
   const hero=ef194Actor('emberfall-player');
   if(hero)hero.name=selectedProfile.name+' · '+heroLabels[selectedProfile.hero];
   initializeHistory();markSaved();
   window.SWYRL_ENGINE_WORKSPACES?.onNativeLoad?.(projectData());
   hub.classList.remove('show');
   busy=false;dialog.close();
   beginPlay();
   if(!ef194.session||!playing){dialog.showModal();show('select');status('Scene loaded, but Play did not start. Use the editor Play button to retry.',true);}else showPresentation();
  }catch(error){console.warn('Emberfall launch menu:',error);if(!previousHub)hub.classList.remove('show');if(!dialog.open)dialog.showModal();status('Could not start the game. '+String(error?.message||error).slice(0,120),true)}
  finally{clearInterval(timer);busy=false;render()}
 };
 window.addEventListener('storage',event=>{if(event.key===key&&dialog.open&&!busy&&screen==='select'){read();render()}});
 // Expose safe diagnostic state, not private character names or writable data.
 window.SWYRL_ENGINE_EMBERFALL_MENU=Object.freeze({inspect:()=>({open:dialog.open,screen,busy,storageOK,presentation:document.body.classList.contains('ef628-game-session'),profiles:profiles.length,selectedHero:profiles.find(p=>p.id===selected)?.hero??null})});
})();
"""
HUD = r""" const profile=currentProject?.template==='emberfall-lanternreach'?currentProject?.arpg?.characterProfile:null;
 const named=!!profile&&typeof profile.name==='string'&&profile.name.length<=24&&['nyx','aeloria'].includes(profile.hero)&&profile.hero===currentProject?.arpg?.playableHero;
 const heading=ef194.hud.querySelector('.ef194-heading span');
 if(heading){heading.id=named?'ef628HeroDisplay':'';const headingText=named?profile.name+' · Lanternreach':'SHATTERED VALE';if(heading.textContent!==headingText)heading.textContent=headingText;}
"""
if SRC.resolve()==OUT.resolve() or OUT.exists(): raise ValueError('New output path required')
shutil.copytree(SRC, OUT)
for fname in ['index.html','modeler.html']:
    path=OUT/fname
    s=path.read_text()
    s=once(s,'<style id="ef625HeroRosterStyle">',STYLE+'<style id="ef625HeroRosterStyle">')
    s=once(s,'<button id="projectBtn">◫ Projects</button>','<button id="projectBtn">◫ Projects</button><button id="ef628LaunchMenu" type="button" title="Open the Emberfall main menu">Game Menu</button>')
    s=once(s,'<div class="project-grid"><section id="ef625HeroRoster"','<div class="project-grid">'+CARD+'<section id="ef625HeroRoster"')
    # Place outside the engine app and other modal wrappers, as a top-layer dialog.
    s=once(s,'</body>',DIALOG+'\n</body>')
    path.write_text(s)
js=OUT/MODULE
s=js.read_text()
# Engine's bundled module already runs after HTML parse; install only when the
# static menu exists, including on the modeler route.
s=once(s,'const se195={mode:"",page:"main"',CODE+'\nconst se195={mode:"",page:"main"')
s=once(s," const by=id=>ef194.hud.querySelector('#'+id);",HUD+" const by=id=>ef194.hud.querySelector('#'+id);")
s=once(s,'const primary=["projectBtn","playBtn","stopBtn","se181EnterVR"];','const primary=["projectBtn","ef628LaunchMenu","playBtn","stopBtn","se181EnterVR"];')
# Top-down Emberfall uses its own ground-target controls and explicitly exits
# Pointer Lock. The old generic PIE request after async Drive loading caused an
# unhandled NotAllowedError on desktop because the original user gesture expired.
s=once(s,'else if(matchMedia("(pointer:fine)").matches)$("viewport").requestPointerLock?.()}function beginSimulate()', 'else if(currentProject?.kind!=="emberfall-arpg"&&matchMedia("(pointer:fine)").matches)$("viewport").requestPointerLock?.()}function beginSimulate()')
js.write_text(s)
assert (OUT/'modeler.html').read_bytes()==(OUT/'index.html').read_bytes()
print('SE628 menu candidate',hashlib.sha256(js.read_bytes()).hexdigest())
