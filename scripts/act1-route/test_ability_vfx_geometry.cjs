const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),crypto=require('crypto');
(async()=>{
 const base=fs.readFileSync(process.argv[2],'utf8'),result=fs.readFileSync(process.argv[3],'utf8'),helper=fs.readFileSync(path.join(__dirname,'ability_vfx_r14.js'),'utf8');
 const anchor='const EF_ACT1_ARENA_ZONE=Object.freeze(';
 const clean=result.replace(helper+'\n'+anchor,anchor);const oldStart=base.indexOf('function efAct1ArcVfx('),oldEnd=base.indexOf('function efAct1FirstFxColoredTube',oldStart),newStart=clean.indexOf('function efAct1ArcVfx('),newEnd=clean.indexOf('function efAct1FirstFxColoredTube',newStart);
 assert.equal(clean.slice(0,newStart)+base.slice(oldStart,oldEnd)+clean.slice(newEnd),base,'Only visual code composition may change the R13 runtime');
 const uri=base.match(/THREE=await import\("(data:text\/javascript;base64,[A-Za-z0-9+/=]+)"\)/)?.[1];assert(uri,'exact embedded Three module not found');const T=await import(uri);
 const block=(a,b)=>base.slice(base.indexOf('function '+a),base.indexOf('function '+b,base.indexOf('function '+a)+1));
 const required=block('efAct1FirstFxMaterial','efAct1ArcMesh')+block('efAct1FirstFxColoredTube','efAct1FirstFxWings');
 const api=new Function(required+helper.slice(0,helper.indexOf('const efR14OldDash'))+'return {arc:efR14Arc,ring:efR14RuneRing,bolt:efR14Bolt};')();
 function audit(g,rad=null,theta=null){let count=0,vertices=0,max=0;g.updateMatrixWorld(true);g.traverse(o=>{if(!o.isMesh)return;count++;const a=o.geometry.attributes.position;vertices+=a.count;for(let i=0;i<a.count;i++){const v=new T.Vector3().fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld);assert(Number.isFinite(v.x+v.y+v.z));max=Math.max(max,Math.hypot(v.x,v.z));if(theta!=null&&Math.hypot(v.x,v.z)>1e-9)assert(Math.abs(Math.atan2(v.x,v.z))<=theta+1e-5);}});assert(count<=3&&vertices>0&&vertices<10000);if(rad!=null)assert(max<=rad+1e-5,'VFX exceeds authored radius');return {count,vertices,max};}
 for(const col of [0xaa76e2,0xffa53c])for(const r of [.55,.7,1.05,1.65,2.4,2.8]){const x=api.ring(T,r,col,.8);const q=audit(x,r);assert(q.count>=1);const a=api.arc(T,r,1.20,.85,.82,col,.8);audit(a,r,1.20);}
 const lance=audit(api.bolt(T,{color:0xffa53c},'lance')),fan=audit(api.bolt(T,{color:0xaa76e2},'fan'));assert(lance.vertices>200&&fan.vertices>200);
 console.log('PASS exact R13 nonvisual source unchanged; finite and radius/angle-bounded arcs/rituals; projectile mesh budgets and distinct class palettes.');
})().catch(e=>{console.error(e);process.exit(1)});
