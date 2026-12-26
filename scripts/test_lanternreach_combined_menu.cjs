'use strict';
// Pure-source/VM diagnostic only. Run independently on a later sealed visual baseline.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const [visualDir,civicDir,combinedDir]=process.argv.slice(2);
const read=dir=>({e:fs.readFileSync(path.join(dir,'swrlz-engine-v11.552.js'),'utf8'),h:fs.readFileSync(path.join(dir,'modeler.html'),'utf8')});
const V=read(visualDir),C=read(civicDir),B=read(combinedDir);
const region=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i+a.length);assert(i>=0&&j>i,[a,b]);return s.slice(i,j)};
const exact=(a,b,start,end)=>assert.equal(region(a,start,end),region(b,start,end),start);
exact(B.e,V.e,'function ef630CreateMenuVisual','(function ef628GameMenu');
exact(B.e,V.e,' const validName=',' function render(){');
exact(B.h,V.h,'<style id="ef630','</style>');
exact(B.h,V.h,'let ef630MenuPreviewCache','window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze');
exact(B.h,V.h,'beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,loadGuardianCharacter:','function disconnect(){');
for(const needle of ['busy=true;visual.close({keepCache:true});status','busy=false;visual.close();dialog.close();','if(dialog.open){visual.resume(screen','function clearPresentation(){','visual.show(which);','updateCivicChoice();updatePreview();'])assert(B.e.includes(needle),needle);
for(const id of ['ef628B13','ef628B11','ef628B09','ef628Civic','ef628CivicNotice'])assert.equal((B.h.match(new RegExp('id="'+id+'"','g'))||[]).length,1);
const menu=region(B.e,'(function ef628GameMenu(){','const se195=');
const scope=region(menu," const mapOptions=['b13','b11','b09'];",' const visual=ef630CreateMenuVisual');
const routes=region(menu,'  const map=selectedMap(),civic=','  const hub=q(');
function fixture(stored){
 const ids=['ef628B13','ef628B11','ef628B09','ef628Civic','ef628CivicNotice'];
 const nodes=Object.fromEntries(ids.map(id=>[id,{checked:id==='ef628B13',disabled:false,textContent:'',addEventListener(name,fn){this[name]=fn}}]));
 for(const id of ids.slice(0,3)){let checked=nodes[id].checked;Object.defineProperty(nodes[id],'checked',{get:()=>checked,set(v){checked=v;if(v)for(const other of ids.slice(0,3))if(id!==other)nodes[other].checked=false}})}
 const store=new Map(stored?[['swyrl.emberfall.town-revision.v1',stored]]:[]);
 const box={q:id=>nodes[id],mapPreferenceKey:'swyrl.emberfall.town-revision.v1',localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},busy:false,status:msg=>box.message=msg,efLanternreachSoloTemplate:(hero,map)=>'solo:'+hero+'-'+map};
 const ctx=vm.createContext(box);vm.runInContext(scope+'\nthis.refresh=updateCivicChoice;this.selected=selectedMap;this.route=function(selectedProfile){'+routes+'return template}',ctx);
 return {nodes,store,box,refresh:box.refresh,selected:box.selected,route:box.route};
}
let f=fixture();f.refresh();assert.equal(f.selected(),'b13');assert(f.nodes.ef628Civic.disabled);assert.equal(f.route({hero:'nyx'}),'solo:nyx-b13');
for(const map of ['b11','b09']){
 let n=f.nodes['ef628'+map.toUpperCase()];n.checked=true;n.change();
 assert.equal(f.selected(),map);assert.equal(f.nodes.ef628Civic.disabled,false);assert(!f.nodes.ef628Civic.checked);
 f.nodes.ef628Civic.checked=true;assert.equal(f.route({hero:'aeloria'}),'emberfall-lanternreach-aeloria-'+map+'-civic');
 f.nodes.ef628B13.checked=true;f.nodes.ef628B13.change();assert.equal(f.selected(),'b13');assert(!f.nodes.ef628Civic.checked);assert(f.nodes.ef628Civic.disabled);
}
f.nodes.ef628Civic.checked=true;assert.equal(f.route({hero:'aeloria'}),undefined);assert.equal(f.selected(),'b13');assert(!f.nodes.ef628Civic.checked);assert(f.box.message.includes('B09 or B11'));
assert.deepEqual([...f.store.keys()],['swyrl.emberfall.town-revision.v1']);
f=fixture('b09');f.refresh();assert.equal(f.selected(),'b09');assert(!f.nodes.ef628Civic.checked);assert.equal(f.route({hero:'aeloria'}),'solo:aeloria-b09');f.box.busy=true;f.refresh();assert(f.nodes.ef628Civic.disabled);
console.log('PASS menu visual factory, preview lifecycle/cache byte-equality, exact profile logic, B13 default and guard, B11/B09 opt-in, only separate map preference persists');
