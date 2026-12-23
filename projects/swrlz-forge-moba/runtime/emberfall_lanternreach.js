// Lanternreach preparation is transactional: no scene mutation until all assets validate.
async function efPrepareLanternreach(THREE,{loadCollision,onProgress=()=>{}}){
 const provider=window.SWYRL_ENGINE_LANTERNREACH_ASSETS;
 if(!provider||typeof loadCollision!=='function')throw Error('Lanternreach asset providers unavailable');
 const archive=await provider.open(onProgress);
 let town,hero;
 try{
 onProgress('Preparing Lanternreach geometry');
 const map=await archive.readModel('Act-I-Lanternreach-B08.json');
 town=efNativeActorVisual(THREE,map);
 onProgress('Preparing Nyxen');
 const character=await archive.readModel('Nyxen-R04-Waist-Flow-Main.json');
 hero=efNativeActorVisual(THREE,character);
 onProgress('Preparing authored collision');
 const collision=efBuildCollision(THREE,await loadCollision('1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl'));
 const y=collision.floor(0,150,0);
 if(y===null||collision.blocked(0,y,150))throw Error('Arrival spawn is not walkable');
 hero.root.position.set(0,y,150);hero.root.rotation.y=Math.PI;
 const root=new THREE.Group();root.name='Lanternreach B08';root.add(town.root,hero.root);
 function update(dx,dz,dt){
 const p=hero.root.position,old=p.clone(),next=collision.move(p,dx,dz);p.copy(next);
 const distance=Math.hypot(p.x-old.x,p.z-old.z),speed=dt>0?distance/dt:0;
 if(distance>1e-5)hero.root.rotation.y=Math.atan2(p.x-old.x,p.z-old.z);
 const clip=speed<.05?'idle':speed<3.5?'walk':speed<6.3?'run':'run_sprint';
 hero.animate(clip,dt);return speed;
 }
 return {root,town,hero,collision,update,dispose(){hero.dispose();town.dispose();root.removeFromParent();}};
 }catch(e){hero?.dispose();town?.dispose();throw e;}
}
