// Authored collision companion, spatially indexed triangle queries.
function efBuildCollision(THREE,doc){
 const w=doc.gameplayLayout?.walkability;if(w?.schema!=='swyrl-walkable-surfaces-v1')throw Error('Missing walkability');
 const radius=w.playerCapsule[0]/2,height=w.playerCapsule[1],step=w.maxStep,cell=8,grid=new Map(),parts=new Map(doc.parts.map(p=>[p.id,p]));
 const key=(x,z)=>Math.floor(x/cell)+','+Math.floor(z/cell);
 for(const [kind,ids] of Object.entries(w.parts))for(const id of ids){
 const p=parts.get(id);if(!p)throw Error('Missing collider '+id);
 const t=p.topologyMesh,m=new THREE.Matrix4().compose(new THREE.Vector3(...p.position),new THREE.Quaternion().setFromEuler(new THREE.Euler(...p.rotation)),new THREE.Vector3(...p.scale));
 const v=[];for(let i=0;i<t.positions.length;i+=3)v.push(new THREE.Vector3().fromArray(t.positions,i).applyMatrix4(m));
 for(let i=0;i<t.indices.length;i+=3){const a=v[t.indices[i]],b=v[t.indices[i+1]],c=v[t.indices[i+2]],tri=new THREE.Triangle(a,b,c),normal=tri.getNormal(new THREE.Vector3()),box=new THREE.Box3().setFromPoints([a,b,c]);if(normal.lengthSq()<.5)continue;
 const item={kind,tri,normal,box};for(let x=Math.floor((box.min.x-radius)/cell);x<=Math.floor((box.max.x+radius)/cell);x++)for(let z=Math.floor((box.min.z-radius)/cell);z<=Math.floor((box.max.z+radius)/cell);z++){const k=x+','+z;if(!grid.has(k))grid.set(k,[]);grid.get(k).push(item);}
 }}
 const ray=new THREE.Ray(),hit=new THREE.Vector3(),point=new THREE.Vector3(),closest=new THREE.Vector3();
 function floor(x,z,y=Infinity){let best=-Infinity;for(const q of grid.get(key(x,z))||[]){if(q.kind==='barriers'||Math.abs(q.normal.y)<.55)continue;ray.origin.set(x,Number.isFinite(y)?y+step+.001:q.box.max.y+1,z);ray.direction.set(0,-1,0);if(ray.intersectTriangle(q.tri.a,q.tri.b,q.tri.c,false,hit)&&hit.y>best)best=hit.y;}return Number.isFinite(best)?best:null;}
 function blocked(x,y,z){for(const q of grid.get(key(x,z))||[]){if(q.kind!=='barriers'||q.box.max.y<=y+step||q.box.min.y>=y+height)continue;for(let h=radius;h<=height-radius+.001;h+=radius*.5){point.set(x,y+h,z);q.tri.closestPointToPoint(point,closest);if(point.distanceToSquared(closest)<radius*radius)return true;}}return false;}
 function move(pos,dx,dz){const out=pos.clone(),n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/(radius*.4)));for(let i=0;i<n;i++){for(const [x,z] of [[dx/n,dz/n],[dx/n,0],[0,dz/n]]){const nx=out.x+x,nz=out.z+z,y=floor(nx,nz,out.y);if(y!==null&&Math.abs(y-out.y)<=step+.001&&!blocked(nx,y,nz)){out.set(nx,y,nz);break;}}}return out;}
 return {floor,blocked,move,radius,height,step,inspect:()=>({parts:parts.size,cells:grid.size})};
}
