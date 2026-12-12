'use strict';
// SE559: extend the native extrusion transaction, preserving sealed base,
// existing cap control IDs, topology validation, selection and Undo.
function transform(s){
 function one(a,b){const i=s.indexOf(a);if(i<0||s.indexOf(a,i+a.length)>=0)throw Error('SE559 anchor missing or ambiguous: '+a.slice(0,130));s=s.slice(0,i)+b+s.slice(i+a.length)}
 const begin=s.indexOf('function extrude(data,triangleIds,options={})'),end=s.indexOf('function deleteFaces(data,triangleIds)',begin);
 if(begin<0||end<begin)throw Error('Native extrusion kernel not found');
 let k=s.slice(begin,end);
 function kern(a,b){if(k.split(a).length!==2)throw Error('SE559 kernel anchor: '+a.slice(0,130));k=k.replace(a,b)}
 kern('const capOptions={scale,leftScale,rightScale,offset,tilt};','const scaleU=options.scaleU??1,scaleV=options.scaleV??1,segments=options.segments??1,taperCurve=options.taperCurve??1;const bounded=(n,a,b)=>typeof n==="number"&&Number.isFinite(n)&&n>=a&&n<=b;if(!bounded(scaleU,.02,8)||!bounded(scaleV,.02,8)||!Number.isInteger(segments)||segments<1||segments>16||!bounded(taperCurve,.25,4))return fail("Invalid cap width, height, segments or taper curve.");const capOptions={scale,leftScale,rightScale,offset,tilt};');
 kern('rightScale!==1||offset.some','rightScale!==1||scaleU!==1||scaleV!==1||offset.some');
 kern('(1+r.boundary.length+r.triangleIds.length)','(1+segments*r.boundary.length+r.triangleIds.length)');
 const a=k.indexOf('const next=extract(data,r),mapping=new Map'),b=k.indexOf('const cap=[];',a);
 if(a<0||b<a)throw Error('Native sidewall anchor missing');
 k=k.slice(0,a)+'const next=extract(data,r),used=[...new Set(r.triangleIds.flatMap(id=>face(data,id)))];if(r.source.vertices+(segments-1)*r.boundary.length+used.length>MAX_VERTICES||r.source.faces+2*segments*r.boundary.length>MAX_FACES)return fail("Extrusion segments exceed native mesh budget.");const u=normalize(sub(point(data,r.boundary[1]),point(data,r.boundary[0]))),v=normalize(cross(r.normal,u));let previous=new Map(r.boundary.map(id=>[id,id])),mapping;const heights=new Map(r.boundary.map(id=>[id,0]));for(let step=1;step<=segments;step++){const t=step/segments,q=t**taperCurve,mix=n=>1+(n-1)*q;mapping=new Map;for(const id of step===segments?used:r.boundary){const rel=sub(point(data,id),r.centroid),scaled=add(r.centroid,add(mul(u,dot(rel,u)*mix(scaleU)),mul(v,dot(rel,v)*mix(scaleV))));const shaped=se466RingKernel.capPoint(scaled,r.centroid,{scale:mix(scale),leftScale:mix(leftScale),rightScale:mix(rightScale),offset:mul(offset,t),tilt:mul(tilt,t)});if(!shaped)return fail("Invalid cap transform.");const pos=add(shaped,mul(r.normal,depth*t)),height=dot(sub(pos,point(data,id)),direction);if(height<=1e-8||heights.has(id)&&height<=heights.get(id)+1e-8)return fail("Cap folds into the previous ring or base. Increase depth or reduce tilt/offset.");if(Number.isFinite(distance)&&height>=distance*.98)return fail("Cap reaches another surface.");heights.set(id,height);mapping.set(id,next.positions.length/3);next.positions.push(...pos);next.uvs.push(...add(uv(data,id),mul(shift,t)))}for(let i=0;i<r.boundary.length;i++){const a=r.boundary[i],b=r.boundary[(i+1)%r.boundary.length],ap=mapping.get(a),bp=mapping.get(b),aa=previous.get(a),bb=previous.get(b);next.indices.push(aa,bb,bp,aa,bp,ap)}previous=mapping}'+k.slice(b);
 kern('capUVShift:[...shift]','capUVShift:[...shift],capScale:scale,scaleU,scaleV,segments,taperCurve');
 s=s.slice(0,begin)+k+s.slice(end);
 one('scale:params.scale,leftScale:params.leftScale,rightScale:params.rightScale,offset:params.offset,tilt:params.tilt});if(operation==="deleteFaces")','scale:params.scale,leftScale:params.leftScale,rightScale:params.rightScale,offset:params.offset,tilt:params.tilt,scaleU:params.scaleU,scaleV:params.scaleV,segments:params.segments,taperCurve:params.taperCurve});if(operation==="deleteFaces")');
 one('"center","radius","pivot","twist"].includes(k))','"center","radius","pivot","twist","scaleU","scaleV","segments","taperCurve"].includes(k))');
 one('function se430BeginnerAmount(operation){','function se559CapParams(p=se430BeginnerState.panel){const read=(id,fallback)=>{const el=p?.querySelector("#modelAtelierWorkshopExtrude"+id);return !el?fallback:el.value.trim()===""?NaN:Number(el.value)};return{scale:read("Scale",1),leftScale:read("Left",1),rightScale:read("Right",1),scaleU:read("U",1),scaleV:read("V",1),segments:read("Segments",1),taperCurve:read("Curve",1),offset:["X","Y","Z"].map(a=>read(a,0)),tilt:["X","Y","Z"].map(a=>read("Tilt"+a,0))}}function se559FacePreview(api,op,params={}){const result=api?.preview(op,op==="extrude"?{...params,...se559CapParams()}:params);const p=se430BeginnerState.panel;if(op==="extrude"&&p){p.dataset.se559Invalid=String(!result?.ok);const status=p.querySelector("#se559CapStatus");if(status)status.textContent=result?.ok?"Cap preview updated.":(result?.reason||result?.error||"Invalid extrusion.")+" Correct the settings before Apply."}return result}function se430BeginnerAmount(operation){');
 one('se430BeginnerSetOperation(id,id==="extrude"?-.35:void 0)','se430BeginnerSetOperation(id,id==="extrude"?.15:void 0)');
 one('se430BeginnerResult(api.preview(operation.value,{amount}))','se430BeginnerResult(se559FacePreview(api,operation.value,{amount}))');
 one('se430BeginnerResult(se430BeginnerAPI()?.preview(operation.value,se430BeginnerAmount(operation.value)?{amount,...ext}:{}))','se430BeginnerResult(se559FacePreview(se430BeginnerAPI(),operation.value,se430BeginnerAmount(operation.value)?{amount}:{}))');
 one('const preview=api.preview(operation2,params);','const preview=se559FacePreview(api,operation2,params);');
 one('const result=api.preview(operation,options);if(result?.ok){status2(operation.charAt(0)','const result=se559FacePreview(api,operation,options);if(result?.ok){status2(operation.charAt(0)');
 const depth='se430BeginnerResult(api().preview(op,{amount:n}))';
 if(s.split(depth).length!==3)throw Error('Expected two guided depth preview paths');
 s=s.split(depth).join('se430BeginnerResult(se559FacePreview(api(),op,{amount:n}))');
 one('Apply:{disabled:!preview.active,reason:preview.active?','Apply:{disabled:!preview.active||op==="extrude"&&p.dataset.se559Invalid==="true",reason:preview.active?');
 one('section.querySelector("#se451Apply").disabled=!preview.active;','section.querySelector("#se451Apply").disabled=!preview.active||op==="extrude"&&p.dataset.se559Invalid==="true";');
 one('if(!operation)return;const op=operation.value,available=state.operations?.[op]','if(!operation)return;if(!preview.active||operation.value!=="extrude")delete p.dataset.se559Invalid;const op=operation.value,available=state.operations?.[op]');
 one('<summary>Extrude shape · scale, offset, tilt</summary>','<summary>Cap shape · taper, scale, offset, rotation</summary>');
 one('<label>Quick cap scale<input id="se466FaceScaleSlider" type="range" min=".02" max="8" step=".01" value="1"></label></div>','<label>Quick cap scale<input id="se466FaceScaleSlider" type="range" min=".02" max="8" step=".01" value="1"></label></div><div class="se466-row"><label>Cap width U<input id="modelAtelierWorkshopExtrudeU" type="number" inputmode="decimal" min=".02" max="8" step=".05" value="1"></label><label>Cap height V<input id="modelAtelierWorkshopExtrudeV" type="number" inputmode="decimal" min=".02" max="8" step=".05" value="1"></label></div><div class="se466-row"><label>Segments<input id="modelAtelierWorkshopExtrudeSegments" type="number" inputmode="numeric" min="1" max="16" step="1" value="1"></label><label>Taper curve<input id="modelAtelierWorkshopExtrudeCurve" type="number" inputmode="decimal" min=".25" max="4" step=".25" value="1"></label></div>');
 one('id="modelAtelierWorkshopExtrudeTiltZ" type="number" min="-180" max="180" step="5" value="0"></label></div>\';block.after(face);','id="modelAtelierWorkshopExtrudeTiltZ" type="number" min="-180" max="180" step="5" value="0"></label></div><div class="se466-row"><button type="button" id="se559ResetCap">Reset cap shape</button></div><output id="se559CapStatus" role="status" aria-live="polite"></output>\';const guided=panel2.querySelector("#se451FaceWorkflow .se451-commit");if(guided)guided.before(face);else block.after(face);');
 one('if(state.preview.active&&state.preview.operation==="extrude")show(se430ModelWorkshop.preview("extrude",faceParams()))','if(state.preview.active&&state.preview.operation==="extrude")se430BeginnerResult(se559FacePreview(se430ModelWorkshop,"extrude",faceParams()))');
 one('liveFace()})}const selectParams=()=>','liveFace()})}face.querySelector("#se559ResetCap").addEventListener("click",()=>{for(const input of face.querySelectorAll("input"))input.value=input.defaultValue;liveFace()});const selectParams=()=>');
 one('if(ring)ring.hidden=selection3.mode!=="vertex"&&!se467Extrude;','if(ring)ring.hidden=selection3.mode!=="vertex";');
 return s;
}
function test(s){
 new Function(s);
 const start=s.indexOf('const se430MeshOps='),end=s.indexOf('const se430BeginnerState=',start);
 const mesh=new Function(s.slice(start,end)+';return se430MeshOps;')();
 const data={positions:[-1,-1,0,1,-1,0,1,1,0,-1,1,0,-1,-1,1,1,-1,1,1,1,1,-1,1,1],uvs:[0,0,1,0,1,1,0,1,0,0,1,0,1,1,0,1],indices:[0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,1,2,6,1,6,5,2,3,7,2,7,6,3,0,4,3,4,7]};
 const original=JSON.stringify(data),assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 const cap=r=>[...new Set(r.selectedFaces.flatMap(i=>r.data.indices.slice(i*3,i*3+3)))].map(i=>r.data.positions.slice(i*3,i*3+3));
 const extent=(p,k)=>Math.max(...p.map(v=>v[k]))-Math.min(...p.map(v=>v[k]));
 const run=opts=>{const r=mesh.extrude(data,[2,3],opts);assert(r.ok,r.reason);assert(mesh.audit(r.data).ok&&r.stats.boundaryEdges===0,'native topology audit failed');assert(r.selectedFaces.length===2&&JSON.stringify(data)===original,'cap selection or base changed');return r};
 const a=run({depth:1,scale:.5});assert(Math.abs(extent(cap(a),0)-1)<1e-8&&a.stats.facesAfter===20&&a.stats.verticesAfter===12,'single cap scale incorrect');
 const b=run({depth:2,scale:.5,scaleU:2,segments:4,taperCurve:2,offset:[.2,0,0],tilt:[0,0,15]});assert(b.stats.facesAfter===44&&b.stats.verticesAfter===24,'segmented topology incorrect');
 const c=run({depth:2,scale:1.5});assert(Math.abs(extent(cap(c),0)-3)<1e-8,'flare incorrect');
 const d=run({depth:2,scaleU:2,scaleV:.5});const widths=[extent(cap(d),0),extent(cap(d),1)].sort((a,b)=>a-b);assert(Math.abs(widths[0]-1)<1e-8&&Math.abs(widths[1]-4)<1e-8,'local axes incorrect');
 const e=run({depth:2,scale:.5});assert(Math.abs(extent(cap(e),0)-extent(cap(a),0))<1e-8,'depth changed cap scale');
 assert(!mesh.extrude(data,[2,3],{depth:1,segments:0}).ok,'invalid segments accepted');
 assert(!mesh.extrude(data,[2,3],{depth:-.3,scale:.5}).ok,'unsafe inward shape accepted');
 assert(!mesh.extrude(data,[2,3],{depth:.05,tilt:[60,0,0]}).ok,'folded cap accepted');
 return {cases:8,sourceUnchanged:true,manifold:true,selectedCap:true};
}
if(require.main===module){const fs=require('node:fs');const output=transform(fs.readFileSync(0,'utf8'));console.error('SE559_CAP_MODIFIER_KERNEL_PASS '+JSON.stringify(test(output)));process.stdout.write(output)}
module.exports={transform,test};
