// Standalone exploration presentation only. No new combat/health state or save fields.
function ef634HandheldPlayActive(s){
 return !!(window.matchMedia('(pointer: coarse)').matches&&Math.min(window.innerWidth,window.innerHeight)<=600&&s?.lanternreach&&currentProject?.arpg?.exploration&&document.body.classList.contains('ef628-game-session')&&!renderer.xr?.isPresenting);
}
function ef634PlaceholderCompanion(s,hide){
 // This exact transient generic combat-demo sphere is not an authored NPC/item.
 // Keep its underlying session behavior and prior visibility; only suppress its
 // visual while the named hero is in standalone exploration presentation.
 const pet=s?.pet;if(!pet||pet.name!=='Wayfarer Lantern · companion'||!pet.userData?.ef194Runtime)return;
 if(hide){if(!Object.prototype.hasOwnProperty.call(s,'ef634PetPriorVisible'))s.ef634PetPriorVisible=pet.visible;pet.visible=false;}
 else if(Object.prototype.hasOwnProperty.call(s,'ef634PetPriorVisible')){pet.visible=s.ef634PetPriorVisible;delete s.ef634PetPriorVisible;}
}
function ef634ClearHandheldHud(){
 ef634PlaceholderCompanion(ef194.session,false);
 const h=ef194.hud;if(!h)return;
 if(h.dataset.ef634Standalone){delete h.dataset.ef634Standalone;h.querySelector('.ef194-heading span')?.removeAttribute('title');}
 const brand=h.querySelector('.ef194-heading strong');if(brand&&brand.textContent!=='EMBERFALL')brand.textContent='EMBERFALL';
}
function ef634HandheldZoom(factor){
 const s=ef194.session;if(!ef634HandheldPlayActive(s))return false;
 s.cameraDistance=THREE.MathUtils.clamp(s.cameraDistance*factor,.73,1.55);
 ef194MoveCamera(true);ef194RefreshHud(true);return true;
}
function ef634RefreshHandheldHud(s,profile,named,active){
 const h=ef194.hud;if(!h)return;
 if(!active){ef634ClearHandheldHud();return;}
 if(h.dataset.ef634Standalone!=='true')h.dataset.ef634Standalone='true';
 ef634PlaceholderCompanion(s,true);
 const heading=h.querySelector('.ef194-heading'),brand=heading?.querySelector('strong'),name=heading?.querySelector('span');
 if(brand&&brand.textContent!=='LANTERNREACH')brand.textContent='LANTERNREACH';
 let role=heading?.querySelector('.ef634-hero-role');
 if(!role&&heading){role=document.createElement('small');role.className='ef634-hero-role';heading.append(role);}
 const hero=named?profile.hero:currentProject?.arpg?.playableHero;
 const heroRole=hero==='aeloria'?'Emberdrake':hero==='nyx'?'Void Duelist':'Exploration';
 if(role&&role.textContent!==heroRole)role.textContent=heroRole;
 if(name){const full=named?profile.name:hero==='aeloria'?'Aeloria':hero==='nyx'?'Nyx':'Wayfarer';if(name.title!==full)name.title=full;}
 let controls=h.querySelector('#ef634ViewControls');
 if(!controls){
  controls=document.createElement('div');controls.id='ef634ViewControls';controls.setAttribute('role','group');controls.setAttribute('aria-label','Adjust game view');
  const make=(id,glyph,label,factor)=>{
   const b=document.createElement('button');b.id=id;b.type='button';b.textContent=glyph;b.setAttribute('aria-label',label);b.title=label;b.onclick=()=>ef634HandheldZoom(factor);controls.append(b);return b;
  };
  make('ef634ZoomOut','−','Zoom farther',1.09);make('ef634ZoomIn','+','Zoom closer',.92);
  h.append(controls);
 }
 const farther=controls.querySelector('#ef634ZoomOut'),closer=controls.querySelector('#ef634ZoomIn');
 if(farther)farther.disabled=s.cameraDistance>=1.55-1e-6;if(closer)closer.disabled=s.cameraDistance<=.73+1e-6;
}
