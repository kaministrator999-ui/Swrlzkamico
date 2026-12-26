'use strict';
const fs=require('fs'),path=require('path'),vm=require('node:vm'),assert=require('node:assert/strict');
const [base,out]=process.argv.slice(2),read=dir=>({e:fs.readFileSync(path.join(dir,'swrlz-engine-v11.552.js'),'utf8'),h:fs.readFileSync(path.join(dir,'modeler.html'),'utf8')});
const b=read(base),c=read(out),region=(s,a,z)=>{const i=s.indexOf(a),j=s.indexOf(z,i+a.length);assert(i>=0&&j>i,[a,z]);return s.slice(i,j)};
const exact=(x,y,a,z)=>assert.equal(region(x,a,z),region(y,a,z),a);
exact(c.e,b.e,'function ef630CreateMenuVisual','(function ef628GameMenu');
exact(c.e,b.e,' const validName=',' function render(explicit=false){');
exact(c.h,b.h,'loadMenuStage:async({signal}={})=>{','function disconnect(){');
exact(c.e,b.e,'function ef634HandheldPlayActive','function ef194RefreshHud(force=false){');
exact(c.h,b.h,'<style id="ef634PortraitPlayStyle">','</style>');
for(const needle of ['busy=true;visual.close({keepCache:true});status','busy=false;visual.close();dialog.close();','if(dialog.open){visual.resume(screen','q(id).disabled=busy;updatePreview(explicit);'])assert(c.e.includes(needle),needle);
assert(!c.e.includes('const efCivicRefs=')&&!c.e.includes('efLanternreachNyxB13Refs')&&!c.h.includes('id="ef628Civic"'));
for(const id of ['ef628B14','ef628B11','ef628B09'])assert.equal((c.h.match(new RegExp('id="'+id+'"','g'))||[]).length,1);
assert(c.h.includes('id="ef628B14" name="ef628MapChoice" type="radio" value="b14" checked'));
const menu=region(c.e,'(function ef628GameMenu(){','const se195=');
const scope=region(menu," const mapOptions=['b14','b11','b09'];",' const visual=ef630CreateMenuVisual');
function fixture(stored){
 const ids=['ef628B14','ef628B11','ef628B09'],nodes=Object.fromEntries(ids.map(id=>[id,{checked:id==='ef628B14',addEventListener(n,f){this[n]=f}}]));
 for(const id of ids){let checked=nodes[id].checked;Object.defineProperty(nodes[id],'checked',{get:()=>checked,set(v){checked=v;if(v)for(const other of ids)if(id!==other)nodes[other].checked=false}})}
 const store=new Map(stored?[['swyrl.emberfall.town-revision.v1',stored]]:[]);
 const box={q:id=>nodes[id],mapPreferenceKey:'swyrl.emberfall.town-revision.v1',localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)}};
 vm.runInContext(scope+'\nthis.selected=selectedMap',vm.createContext(box));return {nodes,store,selected:box.selected};
}
let f=fixture();assert.equal(f.selected(),'b14');
for(const map of ['b11','b09','b14']){const n=f.nodes['ef628'+map.toUpperCase()];n.checked=true;n.change();assert.equal(f.selected(),map)}
assert.deepEqual([...f.store.keys()],['swyrl.emberfall.town-revision.v1']);assert.equal(fixture('b09').selected(),'b09');assert.equal(fixture('b13').selected(),'b14');
console.log('PASS landscape HUD and visual/Drive preview/provider identity, unchanged profile schema, new default and old explicit map choices, held B13/civic absent');
