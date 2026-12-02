/* Native Vesper Model Atelier starter. No separate renderer or service. */
const seVesperTemplate='model-atelier-vesper-moonveil';
let seVesperLoading=false;
function seValidateVesper(source){
 const project=source?.project, m=project?.modelAtelier, parts=m?.parts;
 if(project?.kind!=='model-atelier'||project.canonicalId!==seVesperTemplate||m?.schema!=='swyrl-model-atelier-v1'||!Array.isArray(parts)||!parts.length||!Array.isArray(source?.scene?.actors))throw Error('Invalid Vesper native project');
 const ids=new Set();let vertices=0,triangles=0;
 for(const p of parts){
  const t=p?.topologyMesh;
  if(p?.kind!=='topologyMesh'||typeof p.id!=='string'||ids.has(p.id)||!Array.isArray(t?.positions)||t.positions.length<9||t.positions.length%3||!Array.isArray(t.uvs)||t.uvs.length!==t.positions.length/3*2||!Array.isArray(t.indices)||t.indices.length%3||!t.positions.every(Number.isFinite)||!t.uvs.every(Number.isFinite)||!t.indices.every(i=>Number.isInteger(i)&&i>=0&&i<t.positions.length/3))throw Error('Invalid mesh: '+p?.id);
  ids.add(p.id);vertices+=t.positions.length/3;triangles+=t.indices.length/3;
 }
 return {parts:parts.length,vertices,triangles};
}
async function seOpenVesper(force=false){
 if(seVesperLoading)return false;
 if(dirty&&!force&&!confirm('Open Vesper and discard unsaved edits?'))return false;
 seVesperLoading=true;
 try{
  toast('Opening Vesper in Model Atelier…');
  const response=await fetch(new URL('scenes/model-atelier-vesper-moonveil.swyrl.json',document.baseURI).href,{cache:'no-cache'});
  if(!response.ok)throw Error('Vesper starter unavailable (HTTP '+response.status+')');
  const source=await response.json(),counts=seValidateVesper(source);
  source.project.template=seVesperTemplate;
  ModelAtelier.close();
  loadProject(source,{workspaceLocal:true});
  if(currentProject?.canonicalId!==seVesperTemplate||currentProject?.kind!=='model-atelier'||currentProject?.modelAtelier?.parts?.length!==counts.parts)throw Error('Native project load failed');
  se232ActivateSelectedModelWorkspace();
  if(window.SWYRL_ENGINE_STUDIOS?.active?.()!=='modeler')window.SWYRL_ENGINE_STUDIOS?.change?.('modeler');
  ModelAtelier.syncProject();
  if(!ModelAtelier.status()?.open||window.SWYRL_ENGINE_WORKSPACES?.active?.()!=='modeler')throw Error('Native Model Atelier not open');
  initializeHistory('Opened Vesper native model starter');markSaved();
  document.getElementById('projectHub')?.classList.remove('show');
  requestAnimationFrame(()=>requestAnimationFrame(()=>window.SWYRL_ENGINE_MODEL_ATELIER?.view?.('front')));
  toast('Vesper · '+counts.parts+' native editable meshes');return true;
 }catch(error){console.error('Vesper starter',error);toast('Vesper could not open: '+String(error?.message||error));return false;}
 finally{seVesperLoading=false;}
}
const seVesperPreviousCreate=createProjectFromTemplate;
createProjectFromTemplate=function(template,force=false){
 if(template===seVesperTemplate)return seOpenVesper(force);
 return seVesperPreviousCreate(template,force);
};
window.SWYRL_ENGINE_VESPER_STARTER=Object.freeze({open:seOpenVesper,validate:seValidateVesper,status:()=>({active:currentProject?.canonicalId===seVesperTemplate,busy:seVesperLoading,cardExists:!!document.querySelector('button[data-project-template="'+seVesperTemplate+'"]')})});
