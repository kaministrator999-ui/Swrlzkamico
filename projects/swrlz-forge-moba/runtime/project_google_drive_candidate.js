/* Google Drive standalone model provider candidate; credentials remain in memory. */
(function installDriveProjectPanel(createProvider) {
 'use strict';
 const SCOPE='https://www.googleapis.com/auth/drive.file';
 let token='',expires=0,epoch=0,busy=false,rows=[],client=null,pickerReady=false,preparing=false,prepared=false,pickerOpen=false;
 const provider=createProvider((...args)=>fetch(...args),()=>Date.now()<expires?token:'');
 const ws=()=>window.SWYRL_ENGINE_WORKSPACES;
 const native=()=>window.SWYRL_ENGINE_MODEL_FORGE_NATIVE;
 const validate=m=>window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(m)===true && window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate?.(m)===true;
 const config=()=>window.SWYRL_ENGINE_DRIVE_CONFIG||{};
 const configured=()=>typeof config().clientId==='string'&&config().clientId.endsWith('.apps.googleusercontent.com')&&/^\d+$/.test(String(config().appId||''));
 let localPickerKey='';
 function pickerKey(){return config().developerKey||localPickerKey;}
 const node=id=>document.getElementById(id);
 const status=(s,error=false)=>{const el=node('seDriveStatus');if(el){el.textContent=s;el.dataset.state=error?'error':'neutral';}};
 const connected=()=>!!token&&Date.now()<expires;
 let expiryTimer=null;
 const cleanError=e=>String(e?.message||e).slice(0,200);
 function disconnect(){
  clearTimeout(expiryTimer);epoch++;token='';expires=0;rows=[];client=null;localPickerKey='';render();status('Drive disconnected for this session.');
 }
 function render(){
  const panel=node('seDriveProjects');if(!panel)return;
  const select=node('seDriveFiles'),selected=select.value;select.replaceChildren();
  const opt=document.createElement('option');opt.value='';opt.textContent='Choose a Drive model';select.append(opt);
  for(const m of rows){const o=document.createElement('option');o.value=m.id;o.textContent=m.name+' · v'+m.version;select.append(o);}
  if(rows.some(m=>m.id===selected))select.value=selected;
  const locked=busy||pickerOpen;
  node('seDriveConnect').disabled=locked||preparing||!configured()||connected();
  node('seDriveChoose').disabled=locked||!connected()||!pickerReady;
  node('seDriveRefresh').disabled=locked||!connected();
  node('seDriveOpen').disabled=locked||!connected()||!select.value;
  node('seDriveSave').disabled=locked||!connected()||!ws()?.modelerActive?.();
  node('seDriveDisconnect').disabled=!token||locked;
 }
 async function run(task){
  if(busy||pickerOpen)return;
  busy=true;const generation=epoch;render();
  try{await task(()=>{if(generation!==epoch||!connected())throw Error('Drive authorization changed.');});}
  catch(e){status(cleanError(e),true);}
  finally{busy=false;render();}
 }
 async function refresh(check=()=>{}){
  const fresh=await provider.list();check();rows=fresh;render();status(rows.length+' authorized native JSON file(s).');
 }
 function script(src,ready){
  if(ready())return Promise.resolve();
  return new Promise((resolve,reject)=>{
   const el=document.createElement('script');let timeout;
   const finish=(err)=>{clearTimeout(timeout);el.onload=null;el.onerror=null;err?reject(err):resolve();};
   el.src=src;el.async=true;el.onload=()=>ready()?finish():finish(Error('Google library did not initialize.'));el.onerror=()=>finish(Error('Google library blocked or unavailable.'));
   timeout=setTimeout(()=>{el.remove();finish(Error('Google library load timed out.'));},15000);document.head.append(el);
  });
 }
 async function prepare(){
  if(prepared||preparing||!configured())return;
  preparing=true;render();
  try{
   await Promise.all([script('https://accounts.google.com/gsi/client',()=>!!window.google?.accounts?.oauth2),script('https://apis.google.com/js/api.js',()=>!!window.gapi?.load)]);
   await new Promise((resolve,reject)=>{window.gapi.load('picker',{callback:resolve,onerror:()=>reject(Error('Picker unavailable.')),timeout:15000,ontimeout:()=>reject(Error('Picker timed out.'))});});
   pickerReady=true;prepared=true;status('Connect Google Drive to authorize individual files.');
  }catch(e){status(cleanError(e),true);}
  finally{preparing=false;render();}
 }
 function connect(){
  if(!prepared){void prepare().then(()=>{if(prepared)status('Google Drive ready. Tap Connect Drive again to authorize.');});return;}
  const generation=++epoch;token='';expires=0;rows=[];render();
  client=window.google.accounts.oauth2.initTokenClient({
   client_id:config().clientId,scope:SCOPE,include_granted_scopes:false,
   callback:response=>{
    if(generation!==epoch)return;
    if(response.error||!response.access_token||!window.google.accounts.oauth2.hasGrantedAllScopes(response,SCOPE)){status('Drive access was not granted.',true);render();return;}
    token=response.access_token;expires=Date.now()+Math.max(0,Number(response.expires_in||0)-30)*1000;
    clearTimeout(expiryTimer);expiryTimer=setTimeout(()=>{disconnect();status('Drive session expired. Connect again.');},Math.max(0,expires-Date.now()));
    render();void run(refresh);
   },
   error_callback:()=>{if(generation===epoch){status('Google authorization was cancelled or blocked.',true);render();}}
  });
  try{client.requestAccessToken({prompt:'consent'});}catch(e){status(cleanError(e),true);}
 }
 function choose(){
  if(!connected()||!pickerReady||busy||pickerOpen)return;
  const generation=epoch,p=window.google.picker;
  if(!pickerKey()){
   const value=window.prompt('Enter the restricted Google Picker browser API key for this session. It will not be stored or committed.');
   if(value===null){status('File selection cancelled.');return;}
   if(!/^[A-Za-z0-9_-]{11,200}$/.test(value.trim())){status('Invalid browser API key format.',true);return;}
   localPickerKey=value.trim();
  }
  try{
   const view=new p.DocsView(p.ViewId.DOCS).setIncludeFolders(true);
   const picker=new p.PickerBuilder().addView(view).setOAuthToken(token).setDeveloperKey(pickerKey())
    .setAppId(String(config().appId)).setOrigin(location.origin).enableFeature(p.Feature.MULTISELECT_ENABLED)
    .setCallback(data=>{
     if(data.action===p.Action.PICKED||data.action===p.Action.CANCEL){
      pickerOpen=false;render();
      if(generation===epoch&&data.action===p.Action.PICKED)void run(refresh);
     }
    }).build();
   pickerOpen=true;render();picker.setVisible(true);
  }catch(e){pickerOpen=false;render();status(cleanError(e),true);}
 }
 function assertIdle(){
  if(!native()?.snapshot||!native()?.replace)throw Error('Native Model Forge import bridge unavailable.');
 }
 async function open(check){
  const id=node('seDriveFiles').value;if(!id)return;
  assertIdle();if(!ws()?.modelerActive?.())throw Error('Open Model Studio first.');
  const before=native().snapshot();if(!before)throw Error('Open a model workspace first.');
  const expected=JSON.stringify(before.document);
  status('Reading the latest Drive revision…');
  const result=await provider.read(id,validate);check();assertIdle();
  if(!ws()?.modelerActive?.())throw Error('Model Studio is no longer active.');
  if(!window.confirm('Open '+result.metadata.name+' from Drive? This replaces the current model. Save any unsaved work first.')){status('Open cancelled. Current model preserved.');return;}
  const outcome=native().replace(result.model,before.token,expected);
  if(outcome?.ok!==true)throw Error(outcome?.reason||'The native model loader rejected this document.');
  document.getElementById('projectHub')?.classList.remove('show');
  status('Opened Drive version '+result.metadata.version+'.');
 }
 async function save(check){
  assertIdle();
  const w=ws();if(!w?.modelerActive?.())throw Error('Open Model Studio first.');
  const model=native().snapshot()?.document;
  if(!validate(model))throw Error('Open a valid model first.');
  const name=window.prompt('Save a new native JSON copy to Google Drive (My Drive).',String(model.name||'Untitled model'));
  if(!name?.trim()){status('Save cancelled.');return;}
  check();status('Uploading a new Drive copy…');
  const saved=await provider.saveCopy(name,model,validate);check();
  rows=[saved,...rows.filter(m=>m.id!==saved.id)];render();node('seDriveFiles').value=saved.id;render();
  status('Drive copy verified · '+saved.name+' · v'+saved.version+'.');
 }
 function install(){
  const pane=node('se170-pane-mine'),hub=node('projectHub');
  if(!pane||pane.hidden||!hub?.classList.contains('show'))return;
  if(node('seDriveProjects')){render();return;}
  const panel=document.createElement('section');panel.id='seDriveProjects';panel.setAttribute('aria-label','Google Drive models');
  const title=document.createElement('h3');title.className='se529-group-heading';title.textContent='Google Drive · Models';
  const controls=document.createElement('div');controls.className='se529-commandbar';
  const select=document.createElement('select');select.id='seDriveFiles';select.setAttribute('aria-label','Authorized Drive model');select.addEventListener('change',render);
  const button=(id,label,action)=>{const el=document.createElement('button');el.id=id;el.type='button';el.className='se529-command';el.textContent=label;el.onclick=action;return el;};
  controls.append(button('seDriveConnect','Connect Drive',connect),button('seDriveChoose','Choose files',choose),button('seDriveRefresh','Refresh Drive',()=>void run(refresh)),button('seDriveOpen','Open latest',()=>void run(open)),button('seDriveSave','Save new copy',()=>void run(save)),button('seDriveDisconnect','Disconnect',disconnect));
  const feedback=document.createElement('p');feedback.id='seDriveStatus';feedback.setAttribute('role','status');
  panel.append(title,controls,select,feedback);const hero=node('se529LibraryHero');if(hero)hero.after(panel);else pane.prepend(panel);
  status(configured()?'Connect Drive to authorize your files.':'Google Drive setup is required on this deployment.');
  render();
 }
 // Public DOM/bridge integration: do not depend on private module closure names.
 document.addEventListener('click',()=>requestAnimationFrame(()=>{const hub=node('projectHub'),pane=node('se170-pane-mine');if(hub?.classList.contains('show')&&pane&&!pane.hidden)install();}),true);
 window.addEventListener('swrlz:project-loaded',()=>queueMicrotask(install));
 window.addEventListener('pagehide',disconnect);
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',install,{once:true});else queueMicrotask(install);
})(function createDriveProvider(fetcher, getToken) {
 const ROOT='https://www.googleapis.com/drive/v3/files';
 const UPLOAD='https://www.googleapis.com/upload/drive/v3/files';
 const LIMIT=32*1024*1024;
 const FIELDS='id,name,mimeType,size,version,modifiedTime,sha256Checksum,trashed,capabilities(canDownload)';
 const fileId=id=>{if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,160}$/.test(id))throw Error('Invalid Drive file ID.');return id;};
 const query=(url,params)=>url+'?'+Object.entries(params).map(([k,v])=>encodeURIComponent(k)+'='+encodeURIComponent(v)).join('&');
 const eligible=m=>m&&m.trashed!==true&&typeof m.name==='string'&&/\.json$/i.test(m.name)&&!String(m.mimeType).startsWith('application/vnd.google-apps.')&&m.capabilities?.canDownload!==false&&Number.isSafeInteger(Number(m.size))&&Number(m.size)>0&&Number(m.size)<=LIMIT&&typeof m.version==='string'&&m.version.length>0;
 async function request(url,options={}) {
  const token=getToken();
  if(!token)throw Error('Connect Google Drive first.');
  const result=await fetcher(url,{...options,headers:{...options.headers,Authorization:'Bearer '+token},redirect:'error',credentials:'omit',cache:'no-store'});
  if(!result.ok)throw Error(result.status===401?'Drive authorization expired. Reconnect.':result.status===403?'Drive denied access. Select the file with Google Picker.':'Drive request failed ('+result.status+').');
  if(getToken()!==token)throw Error('Drive connection changed during the request.');
  return result;
 }
 async function meta(id) {
  const m=await (await request(query(ROOT+'/'+fileId(id),{fields:FIELDS}))).json();
  if(m.id!==id)throw Error('Drive returned a different file.');
  return m;
 }
 async function list(){
  const items=[];let pageToken='';let pages=0;
  do{
   const params={q:'trashed = false',fields:'nextPageToken,files('+FIELDS+')',pageSize:'100',orderBy:'modifiedTime desc'};
   if(pageToken)params.pageToken=pageToken;
   const body=await (await request(query(ROOT,params))).json();
   if(!Array.isArray(body.files))throw Error('Invalid Drive listing.');
   for(const m of body.files)if(eligible(m)){fileId(m.id);items.push(m);}
   pageToken=body.nextPageToken||'';
   if(++pages>=100&&pageToken)throw Error('Drive list exceeds the safe page limit.');
  }while(pageToken);
  return items;
 }
 function parseModel(raw,validate){
  const model=JSON.parse(raw);
  if(model?.schema!=='swyrl-model-atelier-v1'||!Array.isArray(model.parts)||!model.parts.length||!validate(model))throw Error('Not a supported native Model Studio JSON document.');
  return model;
 }
 async function read(id,validate){
  const before=await meta(id);
  if(!eligible(before))throw Error('Only authorized native JSON files up to 32 MiB can be opened.');
  const response=await request(query(ROOT+'/'+fileId(id),{alt:'media'}));
  if(!response.body?.getReader)throw Error('Streaming Drive downloads are unavailable in this browser.');
  const reader=response.body.getReader(),chunks=[];let total=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>LIMIT)throw Error('Drive file exceeds 32 MiB.');chunks.push(value);}}
  catch(e){await reader.cancel().catch(()=>{});throw e;}
  finally{reader.releaseLock();}
  const bytes=new Uint8Array(total);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length;}
  const after=await meta(id);
  if(before.version!==after.version||before.size!==after.size||total!==Number(before.size))throw Error('Drive file changed during download. Refresh and reopen.');
  if(after.sha256Checksum){
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
   if(hash!==after.sha256Checksum.toLowerCase())throw Error('Drive file checksum mismatch.');
  }
  return {model:parseModel(new TextDecoder('utf-8',{fatal:true}).decode(bytes),validate),metadata:after};
 }
 async function saveCopy(name,model,validate){
  if(!validate(model)||model?.schema!=='swyrl-model-atelier-v1')throw Error('Invalid native model.');
  const bytes=new TextEncoder().encode(JSON.stringify(model));
  if(bytes.length>LIMIT)throw Error('Model exceeds 32 MiB.');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
  const filename=String(name||'Untitled model').trim().replace(/[\x00-\x1f]/g,'').slice(0,140).replace(/\.json$/i,'')+'.json';
  const initiation=await request(query(UPLOAD,{uploadType:'resumable',fields:FIELDS}),{
   method:'POST',headers:{'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'application/json','X-Upload-Content-Length':String(bytes.length)},body:JSON.stringify({name:filename,mimeType:'application/json'})});
  const session=initiation.headers.get('Location');
  if(!session||!/^https:\/\/www\.googleapis\.com\/upload\/drive\/v3\/files(?:\?|\/)/.test(session))throw Error('Drive returned an invalid upload session.');
  const result=await (await request(session,{method:'PUT',headers:{'Content-Type':'application/json'},body:bytes})).json();
  const saved=await meta(fileId(result.id));
  if(!eligible(saved)||Number(saved.size)!==bytes.length||saved.sha256Checksum?.toLowerCase()!==hash)throw Error('Drive did not confirm the saved bytes. Refresh before creating another copy.');
  return saved;
 }
 return Object.freeze({list,meta,read,saveCopy,parseModel,eligible});
});
