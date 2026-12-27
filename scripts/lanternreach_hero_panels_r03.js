// Four independent, transient character panels over the handheld exploration
// world. No gameplay statistics, item shapes, skill unlocks or save fields invented.
const ef637PanelKeys=Object.freeze(['stats','equipped','skills','inventory']);
const ef637Panels={session:null,root:null,open:new Set()};
// Original Emberfall empty-slot silhouettes. No item art or occupied-state claims.
const ef637SlotShapes=Object.freeze({
 helm:'<path d="M5 20V11L8 6l4-3 4 3 3 5v9l-4-2v-5H9v5z"/><path d="M8 10h8M12 3v6"/>',
 armor:'<path d="M8 4l4 3 4-3 5 4-3 5-2-2v9H8v-9l-2 2-3-5z"/><path d="M9 9l3 2 3-2M12 11v7"/>',
 weapon:'<path d="M15 3l6 1-2 6-9 10-4-4z"/><path d="M13 12l-8 8M3 17l4 4M4 21l-1 1"/>',
 offhand:'<path d="M12 3l8 4v7c0 4-4 7-8 9-4-2-8-5-8-9V7z"/><path d="M12 7v11M8 11h8"/>',
 gloves:'<path d="M7 20l-1-8 1-6 2 1 1 5V4l2-1 1 8V5l2-1 1 8 1-5 2 1-1 12z"/><path d="M8 17h9"/>',
 boots:'<path d="M7 3h8l-1 10 4 3 4 2v3H4v-4l3-4z"/><path d="M5 17h13M8 8h6"/>',
 belt:'<path d="M3 9h18v6H3z"/><rect x="9" y="7" width="6" height="10" rx="1"/><path d="M11 12h3"/>',
 amulet:'<path d="M4 3c0 6 3 10 8 14 5-4 8-8 8-14"/><path d="M12 12l4 5-4 5-4-5z"/>',
 ring:'<circle cx="12" cy="14" r="7"/><path d="M8 6l2-3h4l2 3-4 4z"/>'
});
const ef637EquipmentSlots=Object.freeze([['weapon','Weapon','weapon'],['helm','Helm','helm'],['amulet','Amulet','amulet'],['offhand','Offhand','offhand'],['armor','Armor','armor'],['gloves','Gloves','gloves'],['ring1','Ring L','ring'],['belt','Belt','belt'],['ring2','Ring R','ring'],['boots','Boots','boots']]);
function ef637EquipmentMarkup(){
 return '<div class="ef638-equip-board" role="group" aria-label="Equipment slot layout, not connected">'+ef637EquipmentSlots.map(([id,label,shape])=>'<div class="ef638-equip-slot" data-slot="'+id+'" role="img" aria-label="'+label+' slot, unassigned" title="'+label+' slot · not connected"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round">'+ef637SlotShapes[shape]+'</svg><span>'+label+'</span></div>').join('')+'</div>';
}
function ef637PanelMarkup(){
 return '<div class="ef637-rail ef637-left" aria-label="Character panels">'+
 '<section class="ef637-panel" data-panel="stats"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Stats"><span aria-hidden="true">◇</span> Stats</button><div class="ef637-content" id="ef637Stats" role="region" aria-label="Character stats" hidden><dl><dt>Character</dt><dd data-ef637="name"></dd><dt>Class</dt><dd data-ef637="class"></dd><dt>Mode</dt><dd>Exploration</dd></dl><p>Combat stats are not configured in Lanternreach yet.</p></div></section>'+
 '<section class="ef637-panel" data-panel="equipped"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef638InventoryScreen"><span aria-hidden="true">♢</span> Equipped</button><div class="ef637-content" hidden></div></section></div>'+
 '<div class="ef637-rail ef637-right" aria-label="Skill and inventory panels">'+
 '<section class="ef637-panel" data-panel="skills"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef637Skills"><span aria-hidden="true">✧</span> Skills</button><div class="ef637-content" id="ef637Skills" role="region" aria-label="Skill tree" hidden><div class="ef637-tree" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div><p>Class skill tree and unlocks are not configured yet.</p></div></section>'+
 '<section class="ef637-panel" data-panel="inventory"><button type="button" class="ef637-toggle" aria-expanded="false" aria-controls="ef638InventoryScreen"><span aria-hidden="true">▦</span> Inventory</button><div class="ef637-content" hidden></div></section></div>';
}
function ef637ApplyPanelState(){
 const root=ef637Panels.root;if(!root)return;
 for(const key of ef637PanelKeys){const panel=root.querySelector('[data-panel="'+key+'"]');if(!panel)continue;const modal=key==='equipped'||key==='inventory',open=modal?ef638InventoryActive()&&ef638Inventory.origin===key:ef637Panels.open.has(key);panel.dataset.open=!modal&&open?'true':'false';panel.querySelector('button').setAttribute('aria-expanded',String(open));panel.querySelector('.ef637-content').hidden=modal||!open;}
}
function ef637TogglePanel(key,force){
 if(!ef637PanelKeys.includes(key)||!ef637Panels.session||ef637Panels.root?.hidden)return false;
 if(key==='equipped'||key==='inventory'){if(force===false||ef638InventoryActive()){ef638CloseInventory();return false;}return ef638OpenInventory(key);}
 const open=typeof force==='boolean'?force:!ef637Panels.open.has(key);if(open)ef637Panels.open.add(key);else ef637Panels.open.delete(key);ef637ApplyPanelState();return open;
}
function ef637ClearHeroPanels(){ef638CloseInventory(false);ef637Panels.session=null;ef637Panels.open.clear();if(ef637Panels.root){ef637Panels.root.hidden=true;ef637ApplyPanelState();}}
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
 ef638RefreshInventory(s,profile,named);
}
// Full-screen inspection uses the existing native hero and WebGL renderer.
// Borrow a render-list reference; never clone or reparent the authored actor.
const ef638Inventory={root:null,session:null,origin:null,scene:null,camera:null,hero:null,parent:null,angle:0,frames:0,viewport:null,error:null,drag:null};
function ef638InventoryActive(){return !!(ef638Inventory.session&&ef638Inventory.root&&!ef638Inventory.root.hidden&&ef194.session===ef638Inventory.session&&!renderer.xr?.isPresenting);}
function ef638InventoryMarkup(){
 return '<header class="ef638-header"><div><strong>EMBERFALL</strong><h2>Character Inventory</h2></div><div class="ef638-identity"><b data-ef638="name">Wayfarer</b><small data-ef638="class"></small></div><button type="button" id="ef638Close" aria-label="Close inventory">× <span>Close</span></button></header>'+
 '<div class="ef638-main"><section class="ef638-column ef638-equipment"><h3>Equipment <small>Unassigned slots</small></h3>'+ef637EquipmentMarkup()+'<p>Visible model gear is not connected to these slots.</p></section>'+
 '<section class="ef638-character" aria-label="Live character inspection"><div id="ef638HeroViewport" tabindex="0" role="region" aria-label="Rotatable 3D character. Drag horizontally or use left and right arrows."><span class="ef638-preview-badge">CURRENT CHARACTER</span><p id="ef638PreviewError" hidden>Live character preview unavailable.</p></div><div class="ef638-rotate"><button type="button" data-rotate="-1" aria-label="Rotate character left">↶</button><button type="button" data-rotate="0" aria-label="Reset front view">Front</button><button type="button" data-rotate="1" aria-label="Rotate character right">↷</button><small>Drag to rotate</small></div></section>'+
 '<section class="ef638-column ef638-backpack"><h3>Backpack <small data-ef638="items">Empty</small></h3><div class="ef638-grid" role="img" aria-label="Empty ten by four jigsaw layout preview">'+('<i></i>'.repeat(40))+'</div><p data-ef638="bagNote">Layout preview · item placement not connected yet.</p></section></div>';
}
function ef638EnsureInventory(){
 const hud=ef194.hud;if(!hud)return null;let r=ef638Inventory.root;if(r&&r.parentElement===hud)return r;
 r=document.createElement('div');r.id='ef638InventoryScreen';r.hidden=true;r.setAttribute('role','dialog');r.setAttribute('aria-modal','true');r.setAttribute('aria-label','Character inventory');r.innerHTML=ef638InventoryMarkup();hud.append(r);ef638Inventory.root=r;
 r.querySelector('#ef638Close').onclick=()=>ef638CloseInventory();
 const rotate=dir=>{ef638Inventory.angle=dir===0?0:ef638Inventory.angle+dir*Math.PI/6};
 for(const b of r.querySelectorAll('[data-rotate]'))b.onclick=()=>rotate(Number(b.dataset.rotate));
 const view=r.querySelector('#ef638HeroViewport');
 view.addEventListener('pointerdown',e=>{if(!ef638InventoryActive())return;ef638Inventory.drag={id:e.pointerId,x:e.clientX};view.setPointerCapture(e.pointerId);e.preventDefault()});
 view.addEventListener('pointermove',e=>{const d=ef638Inventory.drag;if(!d||d.id!==e.pointerId)return;ef638Inventory.angle-=(e.clientX-d.x)*.012;d.x=e.clientX;e.preventDefault()});
 for(const key of ['pointerup','pointercancel','lostpointercapture'])view.addEventListener(key,e=>{if(ef638Inventory.drag?.id===e.pointerId)ef638Inventory.drag=null});
 view.addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home'].includes(e.key)){e.preventDefault();e.stopPropagation();rotate(e.key==='Home'?0:e.key==='ArrowLeft'?-1:1)}});
 r.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();ef638CloseInventory()}else if(e.key==='Tab'){const nodes=[...r.querySelectorAll('button,[tabindex="0"]')],i=nodes.indexOf(document.activeElement);if(e.shiftKey&&i<=0){e.preventDefault();nodes.at(-1)?.focus()}else if(!e.shiftKey&&i===nodes.length-1){e.preventDefault();nodes[0]?.focus()}}});
 r.addEventListener('wheel',e=>e.stopPropagation(),{passive:true});return r;
}
function ef638RefreshInventory(s,profile,named){
 const r=ef638EnsureInventory();if(!r)return;const hero=named?profile.hero:currentProject?.arpg?.playableHero,set=(k,v)=>{const n=r.querySelector('[data-ef638="'+k+'"]');if(n&&n.textContent!==v)n.textContent=v};
 set('name',named?profile.name:hero==='aeloria'?'Aeloria':'Nyx');set('class',hero==='aeloria'?'Emberdrake':'Void Duelist');const count=Array.isArray(s.inventory)?s.inventory.length:0;
 set('items',count?String(count)+' collected '+(count===1?'item':'items'):'Empty');set('bagNote',count?'Items exist in the native loot list; jigsaw shape/placement data is not connected yet.':'Layout preview · item placement not connected yet.');
}
function ef638OpenInventory(origin){
 const s=ef194.session,r=ef638EnsureInventory();if(!s?.lanternreach?.hero?.root||!r||!ef634HandheldPlayActive(s)||renderer.xr?.isPresenting)return false;
 const v=ef638Inventory;v.session=s;v.origin=origin;v.hero=s.lanternreach.hero.root;v.parent=v.hero.parent;v.angle=0;v.frames=0;v.viewport=null;v.error=null;
 const preview=new THREE.Scene();preview.background=new THREE.Color(0x111923);preview.add(new THREE.HemisphereLight(0xe6ebff,0x444035,2.2));
 const center=v.hero.getWorldPosition(new THREE.Vector3());
 const key=new THREE.DirectionalLight(0xffe2b5,3.2);key.position.copy(center).add(new THREE.Vector3(3,5,4));preview.add(key);key.target.position.copy(center);preview.add(key.target);
 const rim=new THREE.DirectionalLight(0xa0bbff,2.1);rim.position.copy(center).add(new THREE.Vector3(-4,3,-4));preview.add(rim);rim.target.position.copy(center);preview.add(rim.target);
 preview.children.push(v.hero);v.scene=preview;v.camera=new THREE.PerspectiveCamera(30,1,.01,1000);
 ef194.down.clear();ef194.resetStick?.();s.target=null;s.attackTarget=null;r.hidden=false;r.dataset.previewError='false';r.querySelector('#ef638PreviewError').hidden=true;ef637ApplyPanelState();r.querySelector('#ef638Close').focus({preventScroll:true});return true;
}
function ef638CloseInventory(restoreFocus=true){
 const v=ef638Inventory,origin=v.origin;if(!v.session)return;
 if(v.scene&&v.hero){const i=v.scene.children.indexOf(v.hero);if(i>=0)v.scene.children.splice(i,1)}
 if(v.root)v.root.hidden=true;v.session=null;v.origin=null;v.scene=null;v.camera=null;v.hero=null;v.parent=null;v.drag=null;
 ef637ApplyPanelState();if(restoreFocus&&origin)ef637Panels.root?.querySelector('[data-panel="'+origin+'"] button')?.focus({preventScroll:true});
}
function ef638RenderInventory(){
 if(!ef638InventoryActive())return false;const v=ef638Inventory,r=v.root,hero=v.hero,sceneArg=v.scene,cam=v.camera;
 const view=r.querySelector('#ef638HeroViewport').getBoundingClientRect(),canvas=renderer.domElement.getBoundingClientRect(),size=renderer.getSize(new THREE.Vector2());
 if(!view.width||!view.height||!canvas.width||!canvas.height)return false;
 const oldViewport=renderer.getViewport(new THREE.Vector4),oldScissor=renderer.getScissor(new THREE.Vector4),oldTest=renderer.getScissorTest(),oldColor=renderer.getClearColor(new THREE.Color),oldAlpha=renderer.getClearAlpha();
 try{
  if(hero.parent!==v.parent||!sceneArg.children.includes(hero))throw Error('Native hero parent changed');
  const box=new THREE.Box3().setFromObject(hero),center=box.getCenter(new THREE.Vector3()),extent=box.getSize(new THREE.Vector3());
  if(!Number.isFinite(extent.y)||extent.y<.2||extent.y>10)throw Error('Native character bounds unavailable');
  cam.aspect=view.width/view.height;cam.fov=30;cam.updateProjectionMatrix();
  const radius=Math.max(extent.y/2,Math.max(extent.x,extent.z)/2/Math.max(.35,cam.aspect))/Math.tan(cam.fov*Math.PI/360)*1.12;
  const q=hero.getWorldQuaternion(new THREE.Quaternion()),front=new THREE.Vector3(0,0,1).applyQuaternion(q);front.y=0;front.normalize();const angle=Math.atan2(front.x,front.z)+v.angle;
  cam.position.copy(center).add(new THREE.Vector3(Math.sin(angle)*radius,extent.y*.035,Math.cos(angle)*radius));cam.lookAt(center);cam.updateMatrixWorld(true);
  const x=Math.max(0,(view.left-canvas.left)/canvas.width*size.x),y=Math.max(0,(canvas.bottom-view.bottom)/canvas.height*size.y),w=Math.min(size.x-x,view.width/canvas.width*size.x),h=Math.min(size.y-y,view.height/canvas.height*size.y);
  renderer.setScissorTest(false);renderer.setViewport(0,0,size.x,size.y);renderer.setClearColor(0x111923,1);renderer.clear(true,true,true);renderer.setViewport(x,y,w,h);renderer.setScissor(x,y,w,h);renderer.setScissorTest(true);renderer.render(sceneArg,cam);v.frames++;v.viewport=[view.width,view.height];return true;
 }catch(e){v.error=String(e?.message||e);r.dataset.previewError='true';r.querySelector('#ef638PreviewError').hidden=false;return true}
 finally{renderer.setViewport(oldViewport);renderer.setScissor(oldScissor);renderer.setScissorTest(oldTest);renderer.setClearColor(oldColor,oldAlpha)}
}
window.SWYRL_ENGINE_HERO_INVENTORY_VIEW=Object.freeze({status:()=>({active:ef638InventoryActive(),angle:ef638Inventory.angle,frames:ef638Inventory.frames,viewport:ef638Inventory.viewport,error:ef638Inventory.error,borrowedNativeHero:!!ef638Inventory.hero&&ef638Inventory.hero.parent===ef638Inventory.parent})});
