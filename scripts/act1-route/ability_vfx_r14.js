/* R14 — original class-specific VFX. Rendering only. Existing cast, damage,
 * collision, cooldown, progression and animation markers are left intact.
 * All geometry stays in existing transient groups, with bounded mesh budgets. */
function efR14Palette(T,color){
 const c=new T.Color(color),warm=c.r>c.b*1.1;
 return {warm,shadow:new T.Color(warm?0x8d2609:0x38256c),mid:new T.Color(warm?0xf26b20:0x8a51e9),hot:new T.Color(warm?0xffd389:0xc4a7ff),white:new T.Color(warm?0xfff3d6:0xf4ebff)};
}
function efR14Mesh(T,p,c,i,opacity=.85){return efAct1FirstFxMesh(T,p,c,i,opacity,T.AdditiveBlending);}
function efR14Push(p,c,v,col,e=1){p.push(...v);c.push(col.r*e,col.g*e,col.b*e);}
function efR14Arc(T,radius,theta=1.16,inner=.78,height=.88,color=0xc28bff,opacity=.88){
 const n=48,m=9,p=[],c=[],ix=[],P=efR14Palette(T,color),base=new T.Color(color);
 const shades=[P.shadow,P.shadow,P.mid,base,P.hot,P.white,P.hot,P.mid,P.shadow],energy=[0,.09,.23,.48,.78,1,.74,.3,0];
 for(let i=0;i<=n;i++){const u=i/n,a=(u*2-1)*theta,tip=Math.max(.002,Math.sin(Math.PI*u)**.62),rOuter=radius*(.69+.303*tip),width=Math.max(.008,(1-inner)*radius)*tip;
  for(let j=0;j<m;j++){const w=j/(m-1),r=rOuter-width*(1-w),vein=.78+.22*Math.sin(u*27*Math.PI+j*.74),edge=energy[j]*tip*(j===5?1:vein);
   efR14Push(p,c,[Math.sin(a)*r,height+.095*Math.sin(a)+.055*Math.sin(u*2*Math.PI)*tip+(w-.5)*.018,Math.cos(a)*r],shades[j],edge);}
  if(i<n)for(let j=0;j<m-1;j++){const q=i*m+j;ix.push(q,q+1,q+m,q+1,q+m+1,q+m);}
 }
 const mesh=efR14Mesh(T,p,c,ix,opacity);mesh.name='R14 · tapered prismatic strike';return mesh;
}
function efR14RuneRing(T,r,color,opaque=.7){
 const g=new T.Group(),P=efR14Palette(T,color),p=[],c=[],ix=[];
 function band(a,b,ri,ro,col,bright=1,y=.012){
  const n=Math.max(4,Math.ceil((b-a)*12)),st=p.length/3;
  for(let j=0;j<=n;j++){const t=a+(b-a)*j/n;for(let k=0;k<3;k++){const rr=r*(ri+(ro-ri)*k/2);efR14Push(p,c,[Math.sin(t)*rr,y,Math.cos(t)*rr],col,bright*[.08,1,.08][k]);}
   if(j<n){const k=st+j*3;ix.push(k,k+1,k+3,k+1,k+4,k+3,k+1,k+2,k+4,k+2,k+5,k+4);}}
 }
 function stroke(a,b,width,col,bright,y=.026){
  const dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)||1,ux=-dz/len*width,uz=dx/len*width,base=p.length/3;
  for(const v of [[a[0]-ux,y,a[1]-uz],[a[0]+ux,y,a[1]+uz],[b[0]+ux,y,b[1]+uz],[b[0]-ux,y,b[1]-uz]])efR14Push(p,c,v,col,bright);
  ix.push(base,base+1,base+2,base,base+2,base+3);
 }
 const v=(a,rr)=>[Math.sin(a)*r*rr,Math.cos(a)*r*rr],TAU=Math.PI*2;
 band(0,TAU,.964,.994,P.hot,.95);band(0,TAU,.90,.955,P.mid,.63);band(0,TAU,.67,.70,P.shadow,.62);
 const count=P.warm?12:10;
 for(let i=0;i<count;i++){const a=i*TAU/count,n=TAU/count;
  band(a+.1,a+n-.1,.775,.81,P.hot,.66);band(a+.09,a+n-.07,.56,.61,P.mid,.41);
  const motif=P.warm?[[a-.10,.73],[a,.89],[a+.10,.73],[a,.65],[a-.10,.73]]:[[a-.125,.75],[a,.86],[a+.125,.75],[a+.06,.65],[a-.06,.65],[a-.125,.75]];
  for(let j=0;j<motif.length-1;j++)stroke(v(...motif[j]),v(...motif[j+1]),r*.009,P.hot,.85);
  stroke(v(a,.57),v(a,.49),r*.009,P.mid,.68);
  stroke(v(a-.035,.92),v(a+.035,.92),r*.008,P.white,.86);
 }
 const floor=efR14Mesh(T,p,c,ix,opaque);floor.name='R14 · inscribed ritual circle';g.add(floor);
 // Fine raised flame or shadow tongues are attached to the ring itself;
 // no continuous opaque wall, and the XZ footprint stays inside the hit radius.
 if(r>1.05){const pp=[],cc=[],ii=[];for(let i=0;i<count;i++){const a=TAU*i/count;const rr=r*.87,x=Math.sin(a)*rr,z=Math.cos(a)*rr,tan=[Math.cos(a),0,-Math.sin(a)],h=Math.min(.36,r*.20),w=r*.045,k=pp.length/3;
  for(const [v,col,e] of [[[x-tan[0]*w,.024,z-tan[2]*w],P.shadow,.28],[[x+tan[0]*w,.024,z+tan[2]*w],P.mid,.35],[[x*.96,h*.42,z*.96],P.hot,.82],[[x*.91,h,z*.91],P.hot,.05]])efR14Push(pp,cc,v,col,e);ii.push(k,k+1,k+2,k,k+2,k+3,k+1,k+3,k+2);}
  const tongues=efR14Mesh(T,pp,cc,ii,.40);tongues.name=P.warm?'R14 · ember tongues':'R14 · void sigil fangs';g.add(tongues);}
 g.name=P.warm?'R14 · ember ritual':'R14 · shadow ritual';return g;
}
function efR14Bolt(T,k,kind){
 const P=efR14Palette(T,k.color),l=kind==='lance'?1.4:.69,w=kind==='lance'?.19:.095,g=new T.Group();
 g.name=kind==='lance'?'R14 · molten spear':'R14 · dusk shard';
 const tube=(pts,rads,pal,ry=.8)=>efAct1FirstFxColoredTube(T,pts,rads,pal,ry,7);
 const core=tube([[0,0,-l*.40],[0,0,-l*.16],[0,0,l*.12],[0,0,l*.43],[0,0,l*.62]],[.002,w*.65,w,w*.55,.002],[P.shadow.getHex(),P.mid.getHex(),P.hot.getHex(),P.white.getHex(),P.hot.getHex()],.68);
 const solid=efAct1FirstFxCombine(T,[core],.92,T.NormalBlending);g.add(solid);
 const filaments=[];
 for(let i=0;i<3;i++){const a=i*Math.PI*2/3;const pts=[];for(let j=0;j<5;j++){const u=j/4,angle=a+u*2.8,rr=w*(.8+.5*Math.sin(Math.PI*u));pts.push([Math.cos(angle)*rr,Math.sin(angle)*rr*.68,-l*.73+u*l*1.25]);}filaments.push(tube(pts,[.001,w*.085,w*.15,w*.085,.001],[P.shadow.getHex(),P.mid.getHex(),P.hot.getHex(),P.white.getHex(),P.hot.getHex()]));}
 g.add(efAct1FirstFxCombine(T,filaments,.81,T.AdditiveBlending));
 return g;
}
function efR14Impact(s,p,color,strength=1){
 const T=THREE,P=efR14Palette(T,color),g=new T.Group();g.name=P.warm?'R14 · ember impact':'R14 · void impact';g.position.copy(p).add(new T.Vector3(0,.19,0));
 const sparks=efAct1FirstFxSparkCloud(T,20,P.hot.getHex(),.025,71);g.add(sparks.mesh);
 const core=efR14Arc(T,.32*strength,.66,.74,.18,P.white.getHex(),.78);g.add(core);const ring=efR14RuneRing(T,.30*strength,color,.55);g.add(ring);
 const update=f=>{const u=Math.min(1,f.age/f.life),fade=(1-u)**1.6;ring.scale.setScalar(.55+.55*u);ring.traverse(m=>{if(m.material)m.material.opacity=.42*fade;});core.material.opacity=.75*fade;
  for(let i=0;i<sparks.s.length;i++){const q=sparks.s[i],a=i*2.39996,rr=(.10+.48*q.u)*u*strength,y=.04+u*(.54+.20*q.v)-u*u*.32;
   efAct1FirstFxSparkSet(sparks,i,Math.cos(a)*rr,y,Math.sin(a)*rr,Math.cos(a),Math.sin(a),.45,.09*(1-u*.6),.023*(1-u*.7));}
  sparks.mesh.material.opacity=fade;sparks.mesh.geometry.attributes.position.needsUpdate=true;
 };update({age:0,life:.35});efAct1SkillFxAdd(s,g,.35,update,true);
}
function efR14Thread(s,origins,target,k){
 const T=THREE,P=efR14Palette(T,k.color),g=new T.Group(),end=target.clone().add(new T.Vector3(0,.48,0)),tubes=[];g.name=P.warm?'R14 · focused molten verdict':'R14 · twin void threads';
 for(const start of origins){const d=end.clone().sub(start),len=d.length();if(len<.015)continue;const axis=d.clone().normalize(),side=new T.Vector3().crossVectors(axis,new T.Vector3(0,1,0));if(side.lengthSq()<1e-6)side.set(1,0,0);side.normalize();
  const points=[start.toArray(),start.clone().lerp(end,.35).toArray(),start.clone().lerp(end,.68).toArray(),end.toArray()];tubes.push(efAct1FirstFxColoredTube(T,points,[.014,.030,.019,.003],[P.hot.getHex(),P.white.getHex(),P.hot.getHex(),P.mid.getHex()],.8,7));
  for(const sign of [-1,1]){const pp=points.map((v,i)=>new T.Vector3(...v).addScaledVector(side,sign*(i===1?.065:i===2?.04:0)).toArray());tubes.push(efAct1FirstFxColoredTube(T,pp,[.003,.013,.010,.001],[P.shadow.getHex(),P.mid.getHex(),P.hot.getHex(),P.mid.getHex()],.65,6));}}
 if(tubes.length){const beam=efAct1FirstFxCombine(T,tubes,.9,T.AdditiveBlending);g.add(beam);efAct1SkillFxAdd(s,g,.27,f=>{beam.material.opacity=.9*(1-f.age/f.life);},true);}
}
function efR14FindNew(s,before){const f=s.act1.skillFx?.at(-1);return f&&f!==before?f:null;}
const efR14OldDash=efAct1DashStart;
function efR14Dash(s,cast){
 const before=s.act1.skillFx?.at(-1);efR14OldDash(s,cast);const f=efR14FindNew(s,before);if(!f)return;
 const T=THREE,g=f.mesh,P=efR14Palette(T,cast.skill.color),n=18,rows=3,p=new Float32Array(n*rows*2*3),c=[],ix=[];
 g.name=P.warm?'R14 · ash step flame trail':'R14 · shadowstep afterimage trail';
 for(let j=0;j<rows;j++)for(let i=0;i<n;i++){const u=i/(n-1),col=j===1?P.hot:P.mid;for(const e of [.08,.75])c.push(col.r*e*u,col.g*e*u,col.b*e*u);if(i<n-1){const k=(j*n+i)*2;ix.push(k,k+1,k+2,k+1,k+3,k+2);}}
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('color',new T.Float32BufferAttribute(c,3));geo.setIndex(ix);
 const ribbons=new T.Mesh(geo,efAct1FirstFxMaterial(T,.85));ribbons.frustumCulled=false;ribbons.name='R14 · bounded motion ribbons';g.add(ribbons);
 const old=f.tick,origin=g.position.clone(),dir=cast.dir,sideX=-dir.z,sideZ=dir.x;let actual=0;
 f.tick=(x,dt)=>{const res=old?.(x,dt);if(s.act1.dash?.cast===cast)actual=Math.max(actual,s.act1.dash.actual);else if(actual===0)actual=Math.min(cast.skill.range,Math.hypot(s.hero.position.x-origin.x,s.hero.position.z-origin.z));const u=Math.min(1,x.age/x.life);
  for(let j=0;j<rows;j++)for(let i=0;i<n;i++){const t=i/(n-1),a=(j*n+i)*6,h=.18+j*.23+Math.sin(t*7+j)*.06,off=(j-1)*.14+Math.sin(t*8+j)*.07,w=.028+.043*t;for(let q=0;q<2;q++){const w2=off+(q? w:-w),k=a+q*3;p[k]=dir.x*actual*t+sideX*w2;p[k+1]=h+u*.13;p[k+2]=dir.z*actual*t+sideZ*w2;}}
  geo.attributes.position.needsUpdate=true;ribbons.material.opacity=.9*(1-u);
  const pts=g.children.find(o=>o.isPoints);const a=pts?.userData?.positions;if(a){for(let i=0;i<a.length/3;i++){const t=i/(a.length/3),off=.10*Math.sin(i*2.3);a[i*3]=dir.x*actual*t+sideX*off;a[i*3+1]=.14+(i%6)*.12+u*.26;a[i*3+2]=dir.z*actual*t+sideZ*off;}pts.geometry.attributes.position.needsUpdate=true;}return res;};
}
const efR14OldWard=efAct1WardStart;
function efR14Ward(s,cast){
 const before=s.act1.skillFx?.at(-1);efR14OldWard(s,cast);const f=efR14FindNew(s,before);if(!f)return;
 const T=THREE,g=f.mesh,P=efR14Palette(T,cast.skill.color),p=[],c=[],ix=[];
 g.name=P.warm?'R14 · drakeward scale bastion':'R14 · veilguard spectral bastion';
 // Keep collision and ward amount exactly as authored. Replace opaque sphere slices by faceted kite/scale panels.
 for(const m of g.children)if(m.material)m.visible=false;
 for(let i=0;i<8;i++){const a=i*Math.PI/4,rr=.94,x=Math.sin(a)*rr,z=Math.cos(a)*rr,tx=Math.cos(a),tz=-Math.sin(a),w=.23,k=p.length/3;
  const v=[[x,.27,z],[x+tx*w,.71,z+tz*w],[x,.98,z],[x-tx*w,.71,z-tz*w],[x*.96,.65,z*.96]];
  for(let j=0;j<v.length;j++)efR14Push(p,c,v[j],j===4?P.mid:P.hot,j===4?.14:.78);ix.push(k,k+1,k+4,k+1,k+2,k+4,k+2,k+3,k+4,k+3,k,k+4);}
 const panel=efR14Mesh(T,p,c,ix,.32);panel.name='R14 · eight translucent shield scales';g.add(panel);
 const old=f.tick;f.tick=(x,dt)=>{const res=old?.(x,dt);const w=s.act1.ward;if(!w)return res;panel.material.opacity=.22+.22*w.remaining/Math.max(1,cast.skill.guard);panel.rotation.y=x.age*.24;return res;};
}
const efR14OldDragon=efAct1EmberBody;
function efR14Dragon(T){
 const g=efR14OldDragon(T);g.name='R14 · living ember drake';
 const t=[];for(const sign of [-1,1]){t.push(efAct1FirstFxColoredTube(T,[[sign*.10,.04,.24],[sign*.22,.11,.03],[sign*.24,.19,-.22],[sign*.15,.29,-.47],[sign*.25,.34,-.75]],[.006,.024,.029,.017,.001],[0xffd788,0xffb63c,0xff7c26,0xd23d0b,0x741a09],.6,7));}
 const plume=efAct1FirstFxCombine(T,t,.72,T.AdditiveBlending);plume.name='R14 · drake flame wisps';g.add(plume);return g;
}
const efR14OldOffhand=efAct1OffhandBlade;
function efR14Offhand(T,k,bolt=false){
 const g=efR14OldOffhand(T,k,bolt),mesh=g.children[0];g.name=bolt?'R14 · released molten crystal':'R14 · emberglass elemental blade';
 // Exactly the R10 clearance-tested geometry: only vertex colors/material are changed.
 if(mesh?.geometry?.attributes?.position){const p=mesh.geometry.attributes.position,colors=[];for(let i=0;i<p.count;i++){const z=p.getZ(i),x=Math.abs(p.getX(i)),u=Math.max(0,Math.min(1,z/.46)),edge=Math.max(0,Math.min(1,x/.062)),hot=.18+.58*edge+.24*u,co=new T.Color(0x48180b).lerp(new T.Color(0xffbd60),hot);colors.push(co.r,co.g,co.b);}mesh.geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3));mesh.material.dispose();mesh.material=new T.MeshBasicMaterial({vertexColors:true,transparent:true,opacity:.90,depthWrite:false,side:T.DoubleSide,toneMapped:false,blending:T.NormalBlending});}
 return g;
}
// Assign only visual helpers. Two utility wrappers retain the original state-changing functions verbatim.
efAct1ArcMesh=efR14Arc;efAct1RuneRing=efR14RuneRing;efAct1TwistedBolt=efR14Bolt;efAct1CombatImpact=efR14Impact;efAct1SequenceThread=efR14Thread;efAct1DashStart=efR14Dash;efAct1WardStart=efR14Ward;efAct1EmberBody=efR14Dragon;efAct1OffhandBlade=efR14Offhand;
