/* Google Drive standalone model provider candidate; short-lived access tokens remain tab-session scoped. */
(function installDriveProjectPanel(createProvider) {
 'use strict';
 const SCOPE='https://www.googleapis.com/auth/drive.file', READ='https://www.googleapis.com/auth/drive.readonly';
 let fullRead=false,canSave=false,authorizing=false,activeTab='local',search='',folders=[],folderPath=[],allModels=false;
 let token='',expires=0,epoch=0,busy=false,rows=[],client=null,pickerReady=false,preparing=false,prepared=false,pickerOpen=false;
 const provider=createProvider((...args)=>fetch(...args),()=>Date.now()<expires?token:'');
 // Narrow authorized archive bridge: never exposes the OAuth token.
 window.SWYRL_ENGINE_DRIVE_ARCHIVES=Object.freeze({read:async(id,onProgress)=>{const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');const result=await provider.readArchive(id,onProgress);if(generation!==epoch||!connected())throw Error('Drive authorization changed.');return result;}});
 // Pinned town package: sequential bounded extraction.
 window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadCollision:async(id,onProgress)=>{if(id!=='1GX9g6_53bAiO3sG_twNgB4rwOXW4OXtl')throw Error('Unexpected collision asset');const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');const result=await provider.read(id,d=>d?.schema==='swyrl-model-atelier-v1'&&Array.isArray(d.parts)&&d.parts.length===119&&!!d.gameplayLayout?.walkability,onProgress);if(generation!==epoch||!connected())throw Error('Drive authorization changed.');if(Number(result.metadata.size)!==2483982)throw Error('Unexpected collision revision size');return result.model;},open:async(onProgress)=>{
  const result=await window.SWYRL_ENGINE_DRIVE_ARCHIVES.read('13oshYBaGPNeMAq1SGtEmdPA6nTwx9WXY',onProgress);
  const bytes=result.bytes, view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!=='bc0018a5689c99bf43da9ed3933cee34e1d973f3d315ae233122ccf2df96e4e3')throw Error('Unexpected Lanternreach package revision.');
  const u16=p=>view.getUint16(p,true),u32=p=>view.getUint32(p,true);
  let end=-1;for(let p=bytes.length-22;p>=Math.max(0,bytes.length-65557);p--){if(u32(p)===0x06054b50&&p+22+u16(p+20)===bytes.length){end=p;break;}}
  if(end<0||u16(end+4)||u16(end+6)||u16(end+8)!==2||u16(end+10)!==2)throw Error('Unsupported town ZIP directory.');
  const expected=new Map([['Act-I-Lanternreach-B08.json',95827523],['Nyxen-R04-Waist-Flow-Main.json',21131719]]);
  const entries=new Map();let p=u32(end+16);const directoryEnd=p+u32(end+12);
  if(directoryEnd!==end)throw Error('Invalid ZIP directory bounds.');
  for(let i=0;i<2;i++){
   if(p+46>directoryEnd||u32(p)!==0x02014b50)throw Error('Invalid ZIP entry.');
   const flags=u16(p+8),method=u16(p+10),packed=u32(p+20),size=u32(p+24),nl=u16(p+28),extra=u16(p+30),comment=u16(p+32),local=u32(p+42);
   if(p+46+nl+extra+comment>directoryEnd)throw Error('Invalid ZIP name bounds.');
   const name=new TextDecoder('utf-8',{fatal:true}).decode(bytes.subarray(p+46,p+46+nl));
   if(!expected.has(name)||entries.has(name)||size!==expected.get(name)||(flags&1)||![0,8].includes(method)||local+30>u32(end+16)||u32(local)!==0x04034b50)throw Error('Unexpected ZIP member.');
   const start=local+30+u16(local+26)+u16(local+28);
   if(start+packed>u32(end+16))throw Error('Invalid ZIP payload bounds.');
   entries.set(name,{start,packed,size,method});p+=46+nl+extra+comment;
  }
  if(p!==directoryEnd)throw Error('Unexpected ZIP directory data.');
  let busy=false;
  return Object.freeze({names:[...entries.keys()],readModel:async(name)=>{
   if(busy)throw Error('Read one town asset at a time.');
   const e=entries.get(name);if(!e)throw Error('Unknown town asset.');
   busy=true;try{
    const blob=new Blob([bytes.subarray(e.start,e.start+e.packed)]);
    const stream=e.method===8?blob.stream().pipeThrough(new DecompressionStream('deflate-raw')):blob.stream();
    const reader=stream.getReader(),out=new Uint8Array(e.size);let offset=0;
    try{for(;;){const {done,value}=await reader.read();if(done)break;if(offset+value.byteLength>out.length)throw Error('Expanded asset exceeds expected size.');out.set(value,offset);offset+=value.byteLength;}}catch(err){await reader.cancel().catch(()=>{});throw err;}finally{reader.releaseLock();}
    if(offset!==e.size)throw Error('Expanded asset size mismatch.');
    const model=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(out));
    if(model.schema!=='swyrl-model-atelier-v1'||model.parts?.length!==(name.startsWith('Act-I')?1193:1)||(!name.startsWith('Act-I')&&!model.rigging))throw Error('Invalid town native model.');
    return model;
   }finally{busy=false;}
  }});
 }});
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
 let expiryTimer=null,resumePending=true,progressLabel='',progressValue=null;
 const sessionKey=()=> 'swrlz.drive.tab-session.v1:'+config().clientId;
 function clearSession(){try{sessionStorage.removeItem(sessionKey());}catch{}}
 function persistSession(){try{sessionStorage.setItem(sessionKey(),JSON.stringify({token,expires,fullRead,canSave}));}catch{}}
 function scheduleExpiry(){clearTimeout(expiryTimer);expiryTimer=setTimeout(()=>{disconnect();status('Drive session expired. Connect again.');},Math.max(0,expires-Date.now()));}
 function restoreSession(){
  if(!configured())return false;
  try{const s=JSON.parse(sessionStorage.getItem(sessionKey())||'null');
   if(!s||typeof s.token!=='string'||!s.token||s.token.length>8192||!Number.isFinite(s.expires)||s.expires<=Date.now()||s.expires>Date.now()+7200000||!(s.fullRead===true||s.canSave===true)){clearSession();return false;}
   token=s.token;expires=s.expires;fullRead=s.fullRead===true;canSave=s.canSave===true;scheduleExpiry();return true;
  }catch{clearSession();return false;}
 }
 function progress(label='',value=null){progressLabel=label;progressValue=value;renderProgress();}
 function renderProgress(){const box=node('seDriveLoading'),bar=node('seDriveProgress'),label=node('seDriveLoadingLabel');if(!box||!bar||!label)return;
  box.hidden=!progressLabel;label.textContent=progressLabel;if(Number.isFinite(progressValue))bar.value=Math.max(0,Math.min(100,progressValue));else bar.removeAttribute('value');
  node('seDriveProjects')?.setAttribute('aria-busy',String(!!progressLabel));
 }
 const cleanError=e=>String(e?.message||e).slice(0,200);
 function disconnect(){
  clearTimeout(expiryTimer);clearSession();resumePending=false;progress();epoch++;token='';expires=0;rows=[];folders=[];folderPath=[];allModels=false;search='';client=null;localPickerKey='';fullRead=false;canSave=false;authorizing=false;render();status('Drive disconnected for this session.');
 }
 function activate(tab){
  activeTab=tab;const pane=node('se170-pane-mine');if(!pane)return;
  pane.dataset.seDriveTab=tab;
  for(const key of ['local','account','drive']){const b=node('seDriveTab-'+key);if(b){b.setAttribute('aria-selected',String(key===tab));b.tabIndex=key===tab?0:-1;}}
  if(tab==='drive'){
   if(resumePending){resumePending=false;if(restoreSession()){render();void run(refresh);return;}}
   if(!connected()&&!prepared&&!preparing)void prepare();
  }
  render();
 }
 function render(){
  const panel=node('seDriveProjects');if(!panel)return;
  const locked=busy||pickerOpen||authorizing||preparing;
  renderProgress();
  node('seDriveConnect').disabled=locked||preparing||!configured()||connected();
  node('seDriveLimited').disabled=locked||preparing||!configured()||connected();
  node('seDriveChoose').disabled=locked||!connected()||fullRead;
  node('seDriveRefresh').disabled=locked||!connected();
  node('seDriveSave').disabled=locked||!connected()||!canSave||!ws()?.modelerActive?.();
  node('seDriveDisconnect').disabled=!token||locked;
  node('seDriveConnect').hidden=connected();node('seDriveLimited').hidden=connected();
  node('seDriveChoose').hidden=!connected()||fullRead;
  node('seDriveRefresh').hidden=!connected();node('seDriveSave').hidden=!connected();
  node('seDriveDisconnect').hidden=!connected();
  const list=node('seDriveCards'),bread=node('seDriveBreadcrumb');list.replaceChildren();bread.replaceChildren();
  const tree=provider.organize(rows,folders);
  while(folderPath.length&&!tree.folders.has(folderPath.at(-1)))folderPath.pop();
  const here=folderPath.at(-1)||'';
  const navigate=path=>{folderPath=path;allModels=false;search='';node('seDriveSearch').value='';render();};
  const crumb=(label,action,disabled=false)=>{const el=document.createElement('button');el.type='button';el.textContent=label;el.disabled=disabled||locked;el.onclick=action;bread.append(el);};
  crumb('Google Drive',()=>navigate([]),!here&&!allModels);
  if(!allModels)folderPath.forEach((id,i)=>crumb('› '+tree.folders.get(id).name,()=>navigate(folderPath.slice(0,i+1)),i===folderPath.length-1));
  if(allModels)crumb('› All models',()=>{},true);
  node('seDriveAll').textContent=allModels?'Folder view':'All models';node('seDriveAll').disabled=locked||!connected();
  const input=node('seDriveSearch');input.value=search;input.placeholder=allModels?'Search all Drive models':'Search this folder';
  const match=m=>m.name.toLowerCase().includes(search.toLowerCase());
  const children=allModels?[]:(tree.childFolders.get(here)||[]).filter(match);
  const matches=(allModels?rows:(tree.childModels.get(here)||[])).filter(match);
  for(const f of children){
   const card=document.createElement('article');card.className='se184-project-card seDriveCard seDriveFolder';card.dataset.driveFolder=f.id;
   const preview=document.createElement('div');preview.className='se184-preview seDrivePreview';preview.setAttribute('aria-label','Folder');
   const symbol=document.createElement('span');symbol.textContent='▰';symbol.setAttribute('aria-hidden','true');preview.append(symbol);
   const info=document.createElement('div');info.className='se184-card-info';const title=document.createElement('strong');title.textContent=f.name;title.title=f.name;
   const meta=document.createElement('small');meta.textContent=(tree.childFolders.get(f.id)||[]).length+' folders · '+(tree.childModels.get(f.id)||[]).length+' JSON files';
   info.append(title,meta);
   const actions=document.createElement('div');actions.className='se184-card-actions';
   const enter=document.createElement('button');enter.type='button';enter.textContent='Open folder';enter.disabled=locked;enter.onclick=()=>navigate([...folderPath,f.id]);
   actions.append(enter);card.append(preview,info,actions);list.append(card);
  }
  for(const m of matches){
   const card=document.createElement('article');card.className='se184-project-card seDriveCard';card.dataset.driveId=m.id;
   const preview=document.createElement('div');preview.className='se184-preview seDrivePreview';preview.setAttribute('aria-label','Generic model file icon');
   const symbol=document.createElement('span');symbol.textContent='◇';symbol.setAttribute('aria-hidden','true');preview.append(symbol);
   const info=document.createElement('div');info.className='se184-card-info';
   const name=document.createElement('strong');name.textContent=m.name.replace(/\.json$/i,'');name.title=m.name;
   const meta=document.createElement('small');meta.textContent=(Number(m.size)/1048576).toFixed(1)+' MiB · v'+m.version;
   const kind=document.createElement('small');kind.textContent=m.appProperties?.swrlzSchema==='swyrl-model-atelier-v1'?'Native model':'JSON · validated on open';
   info.append(name,meta,kind);
   const actions=document.createElement('div');actions.className='se184-card-actions';
   const openButton=document.createElement('button');openButton.type='button';openButton.textContent='Open';openButton.dataset.driveOpen=m.id;
   openButton.disabled=locked||!connected()||!ws()?.modelerActive?.();
   openButton.onclick=()=>void run(check=>open(m.id,check),'Opening '+m.name+'…');
   actions.append(openButton);card.append(preview,info,actions);list.append(card);
  }
  node('seDriveCount').textContent=connected()?children.length+' folders · '+matches.length+' JSON files'+(fullRead?' · '+rows.length+' discovered total':' · approved files only'):'Connect to browse your Drive models.';
  node('seDriveSearch').disabled=!connected();
 }
 async function run(task,label='Loading Drive library…'){
  if(busy||pickerOpen||authorizing)return;
  busy=true;const generation=epoch;progress(label);render();
  try{await task(()=>{if(generation!==epoch||!connected())throw Error('Drive authorization changed.');});}
  catch(e){if(e?.status===401){disconnect();if(activeTab==='drive'&&!prepared&&!preparing)void prepare();}status(cleanError(e),true);}
  finally{busy=false;if(!preparing)progress();render();}
 }
 async function refresh(check=()=>{}){
  progress('Loading Drive folders and models…');
  try{const cached=await provider.cachedList();check();rows=cached.models;folders=cached.folders;render();}catch(e){check();}
  const fresh=await provider.list(true,({models,folders,pages})=>progress('Scanning Drive · '+folders+' folders · '+models+' JSON files · page '+pages));check();rows=fresh.models;folders=fresh.folders;render();status(rows.length?'Browse folders or open a model card.':'No compatible-size JSON files found.');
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
  preparing=true;progress('Preparing Google Drive connection…');render();
  try{
   await script('https://accounts.google.com/gsi/client',()=>!!window.google?.accounts?.oauth2);
   prepared=true;status('Connect to discover Drive JSON files, or choose limited file access.');
  }catch(e){status(cleanError(e),true);}
  finally{preparing=false;progress();render();}
 }
 function connect(discover=true){
  if(!prepared){void prepare().then(()=>{if(prepared)status('Google Drive ready. Tap Connect again to authorize.');});return;}
  if(authorizing)return;
  clearSession();resumePending=false;const generation=++epoch;token='';expires=0;rows=[];folders=[];folderPath=[];allModels=false;search='';fullRead=false;canSave=false;authorizing=true;progress('Waiting for Google authorization…');render();
  try{client=window.google.accounts.oauth2.initTokenClient({
   client_id:config().clientId,scope:discover?READ+' '+SCOPE:SCOPE,include_granted_scopes:false,
   callback:response=>{
    if(generation!==epoch)return;
    authorizing=false;progress();
    const granted=scope=>window.google.accounts.oauth2.hasGrantedAllScopes(response,scope);
    if(response.error||!response.access_token||!(granted(READ)||granted(SCOPE))){status('Drive access was not granted.',true);render();return;}
    fullRead=granted(READ);canSave=granted(SCOPE);
    token=response.access_token;expires=Date.now()+Math.max(0,Number(response.expires_in||0)-30)*1000;
    if(!connected()){disconnect();status('Google returned an expired authorization. Connect again.',true);return;}
    persistSession();scheduleExpiry();
    render();void run(refresh);
   },
   error_callback:()=>{if(generation===epoch){authorizing=false;progress();status('Google authorization was cancelled or blocked.',true);render();}}
  });
  client.requestAccessToken({prompt:'consent'});}catch(e){authorizing=false;progress();status(cleanError(e),true);render();}
 }
 async function choose(){
  if(!connected()||fullRead||busy||pickerOpen)return;
  if(!pickerReady){pickerOpen=true;progress('Loading Google file picker…');render();try{await script('https://apis.google.com/js/api.js',()=>!!window.gapi?.load);await new Promise((resolve,reject)=>window.gapi.load('picker',{callback:resolve,onerror:()=>reject(Error('Picker unavailable.')),timeout:15000,ontimeout:()=>reject(Error('Picker timed out.'))}));pickerReady=true;}catch(e){status(cleanError(e),true);return;}finally{pickerOpen=false;progress();render();}}
  if(!connected())return;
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
 async function open(id,check){
  if(!id||!rows.some(m=>m.id===id))return;
  assertIdle();if(!ws()?.modelerActive?.())throw Error('Open Model Studio first.');
  const before=native().snapshot();if(!before)throw Error('Open a model workspace first.');
  const expected=JSON.stringify(before.document);
  status('Reading the latest Drive revision…');
  const result=await provider.read(id,validate,({phase,loaded,total})=>progress(phase==='verify'?'Verifying model and revision…':'Downloading model · '+(loaded/1048576).toFixed(1)+' / '+(total/1048576).toFixed(1)+' MiB',phase==='verify'?null:100*loaded/total));check();assertIdle();
  if(!ws()?.modelerActive?.())throw Error('Model Studio is no longer active.');
  if(!window.confirm('Open '+result.metadata.name+' from Drive? This replaces the current model. Save any unsaved work first.')){status('Open cancelled. Current model preserved.');return;}
  progress('Loading model into Studio…');
  await new Promise(resolve=>setTimeout(resolve,0));check();
  const outcome=native().replace(result.model,before.token,expected);
  if(outcome?.ok!==true)throw Error(outcome?.reason||'The native model loader rejected this document.');
  document.getElementById('projectHub')?.classList.remove('show');
  status('Opened Drive version '+result.metadata.version+'.');
 }
 async function save(check){
  assertIdle();
  if(!canSave)throw Error('Authorize file creation to save to Drive.');
  const w=ws();if(!w?.modelerActive?.())throw Error('Open Model Studio first.');
  const model=native().snapshot()?.document;
  if(!validate(model))throw Error('Open a valid model first.');
  const name=window.prompt('Save a new native JSON copy to Google Drive (My Drive).',String(model.name||'Untitled model'));
  if(!name?.trim()){status('Save cancelled.');return;}
  check();status('Uploading a new Drive copy…');progress('Uploading and verifying Drive copy…');
  const saved=await provider.saveCopy(name,model,validate);check();
  rows=[saved,...rows.filter(m=>m.id!==saved.id)];render();
  status('Drive copy verified · '+saved.name+' · v'+saved.version+'.');
 }
 function install(){
  const pane=node('se170-pane-mine'),hub=node('projectHub');
  if(!pane||pane.hidden||!hub?.classList.contains('show'))return;
  if(node('seDriveProjects')){if(pane.firstElementChild!==node('seDriveTabs'))pane.prepend(node('seDriveTabs'));render();return;}
  const tabs=document.createElement('div');tabs.id='seDriveTabs';tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Project storage');
  for(const [key,label] of [['local','On this device'],['account','§Chat account'],['drive','Google Drive']]){
   const tab=document.createElement('button');tab.id='seDriveTab-'+key;tab.type='button';tab.setAttribute('role','tab');tab.setAttribute('aria-selected','false');tab.textContent=label;tab.onclick=()=>activate(key);
   tab.onkeydown=e=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();const keys=['local','account','drive'];const next=e.key==='Home'?0:e.key==='End'?2:(keys.indexOf(key)+(e.key==='ArrowRight'?1:2))%3;activate(keys[next]);node('seDriveTab-'+keys[next]).focus();};
   tabs.append(tab);
  }
  const panel=document.createElement('section');panel.id='seDriveProjects';panel.setAttribute('aria-label','Google Drive models');
  const title=document.createElement('h3');title.className='se529-group-heading';title.textContent='Google Drive models';
  const controls=document.createElement('div');controls.className='seDriveControls';
  const button=(id,label,action)=>{const el=document.createElement('button');el.id=id;el.type='button';el.className='se529-command';el.textContent=label;el.onclick=action;return el;};
  controls.append(button('seDriveConnect','Connect & discover',()=>connect(true)),button('seDriveLimited','Limited file access',()=>connect(false)),button('seDriveChoose','Approve files',()=>void choose()),button('seDriveRefresh','Refresh',()=>void run(refresh)),button('seDriveSave','Save new copy',()=>void run(save,'Preparing model upload…')),button('seDriveDisconnect','Disconnect',disconnect));
  const note=document.createElement('p');note.className='seDriveNote';note.textContent='Discover uses read-only access to Drive plus permission to create app files. Limited access uses Google Picker. Files are validated when opened; switch to Modeling to load a model.';
  const input=document.createElement('input');input.id='seDriveSearch';input.type='search';input.placeholder='Search Drive JSON files';input.setAttribute('aria-label','Search Drive models');input.oninput=()=>{search=input.value;render();};
  const nav=document.createElement('div');nav.className='seDriveNavigation';const bread=document.createElement('nav');bread.id='seDriveBreadcrumb';bread.setAttribute('aria-label','Drive folder path');const all=button('seDriveAll','All models',()=>{allModels=!allModels;search='';render();});nav.append(bread,all);
  const count=document.createElement('p');count.id='seDriveCount';
  const feedback=document.createElement('p');feedback.id='seDriveStatus';feedback.setAttribute('role','status');
  const loading=document.createElement('div');loading.id='seDriveLoading';loading.hidden=true;loading.setAttribute('role','status');loading.setAttribute('aria-live','polite');
  const loadingLabel=document.createElement('div');loadingLabel.id='seDriveLoadingLabel';const bar=document.createElement('progress');bar.id='seDriveProgress';bar.max=100;bar.setAttribute('aria-label','Drive operation progress');loading.append(loadingLabel,bar);
  const list=document.createElement('div');list.id='seDriveCards';
  panel.append(title,note,controls,nav,input,loading,count,feedback,list);pane.prepend(tabs);pane.append(panel);
  if(!node('seDriveLibraryStyle')){
   const style=document.createElement('style');style.id='seDriveLibraryStyle';style.textContent=`
#se170-pane-mine #seDriveTabs{display:flex;gap:8px;margin:0 0 14px}
#seDriveTabs button{flex:1;min-width:0;min-height:42px;padding:8px;color:#dce8f5;background:#22334a;border:1px solid #49627b;border-radius:9px;font:700 12px system-ui;cursor:pointer}
#seDriveTabs button[aria-selected=true]{background:#523e76;border-color:#b68beb;color:#fff}
#se170-pane-mine[data-se-drive-tab=drive]>:not(#seDriveTabs):not(#seDriveProjects),
#se170-pane-mine[data-se-drive-tab=local]>#seDriveProjects,
#se170-pane-mine[data-se-drive-tab=local]>#se529CloudHeading,
#se170-pane-mine[data-se-drive-tab=local]>#se170-library-status,
#se170-pane-mine[data-se-drive-tab=local]>.se170-project-list,
#se170-pane-mine[data-se-drive-tab=account]>#seDriveProjects,
#se170-pane-mine[data-se-drive-tab=account]>#se529LocalHeading,
#se170-pane-mine[data-se-drive-tab=account]>#se184LocalCards{display:none!important}
#seDriveProjects .seDriveControls{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
#seDriveProjects [hidden]{display:none!important}
#seDriveProjects .seDriveNote,#seDriveStatus,#seDriveCount{font-size:12px;color:#b9cbdc;margin:8px 0;overflow-wrap:anywhere}
#seDriveStatus[data-state=error]{color:#ffc1bb}
#seDriveLoading{position:sticky;top:0;z-index:2;margin:10px 0;padding:12px;border:1px solid #527b99;border-radius:9px;background:#19384c;color:#ecf6ff;font-size:13px;font-weight:600}
#seDriveProgress{display:block;width:100%;height:12px;margin-top:8px;accent-color:#b68beb}
#seDriveProgress:not([value]){animation:seDrivePulse 1.2s ease-in-out infinite alternate}
@keyframes seDrivePulse{from{opacity:.55}to{opacity:1}}
@media(prefers-reduced-motion:reduce){#seDriveProgress:not([value]){animation:none}}
#seDriveSearch{width:100%;box-sizing:border-box;background:#142437;color:#edf5ff;border:1px solid #526b82;border-radius:8px;padding:10px;font:14px system-ui}
#seDriveProjects .seDriveNavigation{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:10px 0;flex-wrap:wrap}
#seDriveBreadcrumb{display:flex;gap:4px;flex-wrap:wrap;min-width:0}
#seDriveBreadcrumb button{background:#24364b;color:#dce8f5;border:1px solid #526b82;border-radius:6px;padding:7px 9px;cursor:pointer;overflow-wrap:anywhere;max-width:100%}
#seDriveBreadcrumb button:disabled{opacity:.8;cursor:default}
#seDriveCards .seDriveFolder .seDrivePreview{color:#f0c675;background:linear-gradient(145deg,#514329,#252b3a)}
#seDriveCards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(190px,100%),1fr));gap:12px;margin-top:14px}
#seDriveCards .seDrivePreview{display:grid;place-items:center;aspect-ratio:16/9;background:linear-gradient(145deg,#1e4257,#172536);color:#8edbd8;font-size:58px;line-height:1}
#seDriveCards .se184-card-info strong{display:block;overflow-wrap:anywhere}
#seDriveCards .se184-card-info small{display:block;margin-top:4px}
#seDriveCards .se184-card-actions{grid-template-columns:1fr}
#seDriveCards button:disabled{opacity:.5;cursor:not-allowed}
`;document.head.append(style);
  }
  status(configured()?'Connect Drive to browse your models.':'Google Drive setup is required on this deployment.');
  activate(activeTab);
 }
 // Public DOM/bridge integration: do not depend on private module closure names.
 document.addEventListener('click',()=>requestAnimationFrame(()=>{const hub=node('projectHub'),pane=node('se170-pane-mine');if(hub?.classList.contains('show')&&pane&&!pane.hidden)install();}),true);
 window.addEventListener('swrlz:project-loaded',()=>queueMicrotask(install));
 // No pagehide disconnect: same-tab reloads reuse only an unexpired access token.
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',install,{once:true});else queueMicrotask(install);
})(function createDriveProvider(fetcher, getToken) {
 const ROOT='https://www.googleapis.com/drive/v3/files';
 const UPLOAD='https://www.googleapis.com/upload/drive/v3/files';
 const LIMIT=200*1024*1024;
 const FIELDS='id,name,mimeType,size,version,modifiedTime,sha256Checksum,trashed,parents,appProperties,capabilities(canDownload)';
 const fileId=id=>{if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,160}$/.test(id))throw Error('Invalid Drive file ID.');return id;};
 const query=(url,params)=>url+'?'+Object.entries(params).map(([k,v])=>encodeURIComponent(k)+'='+encodeURIComponent(v)).join('&');
 const eligible=m=>m&&m.trashed!==true&&typeof m.name==='string'&&/\.json$/i.test(m.name)&&!String(m.mimeType).startsWith('application/vnd.google-apps.')&&m.capabilities?.canDownload!==false&&Number.isSafeInteger(Number(m.size))&&Number(m.size)>0&&Number(m.size)<=LIMIT&&typeof m.version==='string'&&m.version.length>0;
 async function request(url,options={}) {
  const token=getToken();
  if(!token)throw Error('Connect Google Drive first.');
  const result=await fetcher(url,{...options,headers:{...options.headers,Authorization:'Bearer '+token},redirect:'error',credentials:'omit',cache:'no-store'});
  if(!result.ok){const e=Error(result.status===401?'Drive authorization expired. Reconnect.':result.status===403?'Drive denied access. Reconnect or approve the file with Google Picker.':'Drive request failed ('+result.status+').');e.status=result.status;throw e;}
  if(getToken()!==token)throw Error('Drive connection changed during the request.');
  return result;
 }
 async function meta(id) {
  const m=await (await request(query(ROOT+'/'+fileId(id),{fields:FIELDS}))).json();
  if(m.id!==id)throw Error('Drive returned a different file.');
  return m;
 }
 async function cacheRequest(path,method='GET'){
  const token=getToken();if(!token)throw Error('Drive authorization required');
  const response=await fetcher('/api/drive-cache/'+path,{method,headers:{'X-Drive-Token':token},credentials:'same-origin',cache:'no-store',redirect:'error'});
  if(!response.ok||token!==getToken())throw Error('Drive cache unavailable');
  return response;
 }
 function cachedRows(state){
  const files=Object.values(state.files||{});
  return {models:files.filter(eligible),folders:files.filter(m=>m.mimeType==='application/vnd.google-apps.folder')};
 }
 async function cachedList(){return cachedRows(await (await cacheRequest('manifest')).json());}
 async function list(withFolders=false,onProgress=()=>{}){
  try{const rows=cachedRows(await (await cacheRequest('sync','POST')).json());return withFolders?rows:rows.models;}catch(e){/* Original authorized Drive transport remains available. */}
  const items=[],folders=[];let pageToken='';let pages=0;
  do{
   const params={q:'trashed = false',fields:'nextPageToken,files('+FIELDS+')',pageSize:'100',orderBy:'modifiedTime desc'};
   if(pageToken)params.pageToken=pageToken;
   const body=await (await request(query(ROOT,params))).json();
   if(!Array.isArray(body.files))throw Error('Invalid Drive listing.');
   for(const m of body.files){if(eligible(m)){fileId(m.id);items.push(m);}else if(withFolders&&m?.mimeType==='application/vnd.google-apps.folder'&&m.trashed!==true&&typeof m.name==='string'){fileId(m.id);folders.push(m);}}
   pageToken=body.nextPageToken||'';
   if(++pages>=100&&pageToken)throw Error('Drive list exceeds the safe page limit.');
   onProgress({models:items.length,folders:folders.length,pages});
  }while(pageToken);
  return withFolders?{models:items,folders}:items;
 }
 // Include only folders that lead to visible JSONs. Missing/inaccessible parents become roots.
 function organize(models,allFolders){
  const known=new Map(allFolders.map(f=>[f.id,f])),folders=new Map(),childFolders=new Map(),childModels=new Map();
  const parent=x=>(x.parents||[]).find(id=>known.has(id)&&id!==x.id)||'';
  for(const m of models){let id=parent(m);const seen=new Set();while(id&&!seen.has(id)){seen.add(id);const f=known.get(id);if(!f)break;folders.set(id,f);id=parent(f);}}
  const safeParent=x=>{const id=parent(x);if(!folders.has(id))return '';const seen=new Set([x.id]);let cursor=id;while(cursor){if(seen.has(cursor))return '';seen.add(cursor);cursor=parent(known.get(cursor)||{});}return id;};
  const put=(map,key,value)=>{if(!map.has(key))map.set(key,[]);map.get(key).push(value);};
  for(const f of folders.values())put(childFolders,safeParent(f),f);
  for(const m of models)put(childModels,safeParent(m),m);
  for(const list of childFolders.values())list.sort((a,b)=>a.name.localeCompare(b.name));
  return {folders,childFolders,childModels};
 }
 function parseModel(raw,validate){
  const model=JSON.parse(raw);
  if(model?.schema!=='swyrl-model-atelier-v1'||!Array.isArray(model.parts)||!model.parts.length||!validate(model))throw Error('Not a supported native Model Studio JSON document.');
  return model;
 }
 async function read(id,validate,onProgress=()=>{}){
  const before=await meta(id);
  if(!eligible(before))throw Error('Only authorized native JSON files up to 200 MiB can be opened.');
  onProgress({phase:'download',loaded:0,total:Number(before.size)});
  const response=await cacheRequest('asset/'+fileId(id)).catch(()=>request(query(ROOT+'/'+fileId(id),{alt:'media'})));
  if(!response.body?.getReader)throw Error('Streaming Drive downloads are unavailable in this browser.');
  const reader=response.body.getReader(),chunks=[];let total=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>LIMIT)throw Error('Drive file exceeds 200 MiB.');chunks.push(value);onProgress({phase:'download',loaded:total,total:Number(before.size)});}}
  catch(e){await reader.cancel().catch(()=>{});throw e;}
  finally{reader.releaseLock();}
  const bytes=new Uint8Array(total);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length;}
  onProgress({phase:'verify',loaded:total,total:Number(before.size)});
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
  if(bytes.length>LIMIT)throw Error('Model exceeds 200 MiB.');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
  const filename=String(name||'Untitled model').trim().replace(/[\x00-\x1f]/g,'').slice(0,140).replace(/\.json$/i,'')+'.json';
  const initiation=await request(query(UPLOAD,{uploadType:'resumable',fields:FIELDS}),{
   method:'POST',headers:{'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'application/json','X-Upload-Content-Length':String(bytes.length)},body:JSON.stringify({name:filename,mimeType:'application/json',appProperties:{swrlzSchema:'swyrl-model-atelier-v1'}})});
  const session=initiation.headers.get('Location');
  if(!session||!/^https:\/\/www\.googleapis\.com\/upload\/drive\/v3\/files(?:\?|\/)/.test(session))throw Error('Drive returned an invalid upload session.');
  const result=await (await request(session,{method:'PUT',headers:{'Content-Type':'application/json'},body:bytes})).json();
  const saved=await meta(fileId(result.id));
  if(!eligible(saved)||Number(saved.size)!==bytes.length||saved.sha256Checksum?.toLowerCase()!==hash)throw Error('Drive did not confirm the saved bytes. Refresh before creating another copy.');
  return saved;
 }
 async function readArchive(id,onProgress=()=>{}){
  const before=await meta(id),size=Number(before.size),limit=200*1024*1024;
  if(before.trashed||before.capabilities?.canDownload===false||!/\.zip$/i.test(before.name)||!Number.isSafeInteger(size)||size<=0||size>limit||!before.version||! /^[a-f0-9]{64}$/i.test(before.sha256Checksum||''))throw Error('Expected a downloadable checksum-verified ZIP up to 200 MiB.');
  const response=await cacheRequest('asset/'+fileId(id)).catch(()=>request(query(ROOT+'/'+fileId(id),{alt:'media'})));
  if(!response.body?.getReader)throw Error('Streaming Drive downloads unavailable.');
  const reader=response.body.getReader(),bytes=new Uint8Array(size);let offset=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;if(offset+value.byteLength>size)throw Error('Archive exceeds declared size.');bytes.set(value,offset);offset+=value.byteLength;onProgress({phase:'download',loaded:offset,total:size});}}
  catch(e){await reader.cancel().catch(()=>{});throw e;}finally{reader.releaseLock();}
  const after=await meta(id);
  if(offset!==size||after.version!==before.version||after.size!==before.size||after.sha256Checksum!==before.sha256Checksum)throw Error('Archive changed during download.');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
  if(hash!==before.sha256Checksum.toLowerCase())throw Error('Archive checksum mismatch.');
  return {bytes,metadata:after};
 }
 return Object.freeze({list,cachedList,meta,read,readArchive,saveCopy,parseModel,eligible,organize});
});
