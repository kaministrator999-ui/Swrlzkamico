// Four independent, transient character panels over the handheld exploration
// world. No gameplay statistics, item shapes, skill unlocks or save fields invented.
const ef637PanelKeys=Object.freeze(['stats','equipped','skills','inventory']);
const ef637Panels={session:null,root:null,open:new Set()};
function ef637PanelMarkup(){
 return '<div class="ef637-rail ef637-left" aria-label="Character panels">'+
 '<section class="ef637-panel" data-panel="stats"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Stats"><span aria-hidden="true">◇</span> Stats</button><div class="ef637-content" id="ef637Stats" role="region" aria-label="Character stats" hidden><dl><dt>Character</dt><dd data-ef637="name"></dd><dt>Class</dt><dd data-ef637="class"></dd><dt>Mode</dt><dd>Exploration</dd></dl><p>Combat stats are not configured in Lanternreach yet.</p></div></section>'+
 '<section class="ef637-panel" data-panel="equipped"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Equipped"><span aria-hidden="true">♢</span> Equipped</button><div class="ef637-content" id="ef637Equipped" role="region" aria-label="Equipped inventory" hidden><div class="ef637-slots"><span>Head</span><span>Chest</span><span>Hands</span><span>Legs</span><span>Feet</span><span>Weapon</span></div><p>Model gear is visible in-game. Equipment slots are not connected yet.</p></div></section></div>'+
 '<div class="ef637-rail ef637-right" aria-label="Skill and inventory panels">'+
 '<section class="ef637-panel" data-panel="skills"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Skills"><span aria-hidden="true">✧</span> Skills</button><div class="ef637-content" id="ef637Skills" role="region" aria-label="Skill tree" hidden><div class="ef637-tree" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div><p>Class skill tree and unlocks are not configured yet.</p></div></section>'+
 '<section class="ef637-panel" data-panel="inventory"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Inventory"><span aria-hidden="true">▦</span> Inventory</button><div class="ef637-content" id="ef637Inventory" role="region" aria-label="Jigsaw inventory" hidden><strong data-ef637="items">Empty</strong><div class="ef637-grid" role="img" aria-label="Empty six by four jigsaw layout preview">'+('<i></i>'.repeat(24))+'</div><p data-ef637="bagNote">Layout preview · item placement not connected yet.</p></div></section></div>';
}
function ef637ApplyPanelState(){
 const root=ef637Panels.root;if(!root)return;
 for(const key of ef637PanelKeys){
  const panel=root.querySelector('[data-panel="'+key+'"]');if(!panel)continue;const open=ef637Panels.open.has(key);
  panel.dataset.open=open?'true':'false';panel.querySelector('button').setAttribute('aria-expanded',String(open));panel.querySelector('.ef637-content').hidden=!open;
 }
}
function ef637TogglePanel(key,force){
 if(!ef637PanelKeys.includes(key)||!ef637Panels.session||ef637Panels.root?.hidden)return false;
 const open=typeof force==='boolean'?force:!ef637Panels.open.has(key);
 if(open)ef637Panels.open.add(key);else ef637Panels.open.delete(key);ef637ApplyPanelState();return open;
}
function ef637ClearHeroPanels(){
 ef637Panels.session=null;ef637Panels.open.clear();if(ef637Panels.root){ef637Panels.root.hidden=true;ef637ApplyPanelState();}
}
function ef637RefreshHeroPanels(s,profile,named,active){
 const hud=ef194.hud;if(!hud||!active||!s){ef637ClearHeroPanels();return;}
 let root=ef637Panels.root;
 if(!root||root.parentElement!==hud){
  root=document.createElement('div');root.id='ef637HeroPanels';root.setAttribute('aria-label','Character and inventory panels');root.innerHTML=ef637PanelMarkup();hud.append(root);ef637Panels.root=root;
  for(const key of ef637PanelKeys){const button=root.querySelector('[data-panel="'+key+'"] button');button.onclick=()=>ef637TogglePanel(key);}
  // The panel itself owns wheel/keyboard focus; the central world and joystick
  // remain live through the untouched portions of the surrounding overlay.
  root.addEventListener('wheel',ev=>ev.stopPropagation(),{passive:true});
  root.addEventListener('focusin',ev=>{ef194.down.clear();ef194.resetStick?.();});
  root.addEventListener('keydown',ev=>{if(ev.key==='Escape'){const key=ev.target?.closest?.('[data-panel]')?.dataset.panel;if(key&&ef637Panels.open.has(key)){ev.preventDefault();ev.stopPropagation();ef637TogglePanel(key,false);root.querySelector('[data-panel="'+key+'"] button')?.focus({preventScroll:true});}}});
 }
 if(ef637Panels.session!==s){ef637Panels.session=s;ef637Panels.open.clear();ef637ApplyPanelState();}
 root.hidden=false;
 const hero=named?profile.hero:currentProject?.arpg?.playableHero;
 const set=(k,v)=>{const n=root.querySelector('[data-ef637="'+k+'"]');if(n&&n.textContent!==v)n.textContent=v;};
 set('name',named?profile.name:hero==='aeloria'?'Aeloria':'Nyx');set('class',hero==='aeloria'?'Emberdrake':'Void Duelist');
 const count=Array.isArray(s.inventory)?s.inventory.length:0;
 set('items',count?String(count)+' collected '+(count===1?'item':'items'):'Empty');
 set('bagNote',count?'Items exist in the native loot list; jigsaw shape/placement data is not connected yet.':'Layout preview · item placement not connected yet.');
}
