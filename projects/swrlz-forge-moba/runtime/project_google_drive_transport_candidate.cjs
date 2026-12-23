/* Standalone model Drive transport, identical factory used by the UI candidate. */
module.exports = function createDriveProvider(fetcher, getToken) {
 const ROOT='https://www.googleapis.com/drive/v3/files';
 const UPLOAD='https://www.googleapis.com/upload/drive/v3/files';
 const LIMIT=32*1024*1024;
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
 async function list(withFolders=false,onProgress=()=>{}){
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
  if(!eligible(before))throw Error('Only authorized native JSON files up to 32 MiB can be opened.');
  onProgress({phase:'download',loaded:0,total:Number(before.size)});
  const response=await request(query(ROOT+'/'+fileId(id),{alt:'media'}));
  if(!response.body?.getReader)throw Error('Streaming Drive downloads are unavailable in this browser.');
  const reader=response.body.getReader(),chunks=[];let total=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>LIMIT)throw Error('Drive file exceeds 32 MiB.');chunks.push(value);onProgress({phase:'download',loaded:total,total:Number(before.size)});}}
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
  if(bytes.length>LIMIT)throw Error('Model exceeds 32 MiB.');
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
  const before=await meta(id),size=Number(before.size),limit=64*1024*1024;
  if(before.trashed||before.capabilities?.canDownload===false||!/\.zip$/i.test(before.name)||!Number.isSafeInteger(size)||size<=0||size>limit||!before.version||! /^[a-f0-9]{64}$/i.test(before.sha256Checksum||''))throw Error('Expected a downloadable checksum-verified ZIP up to 64 MiB.');
  const response=await request(query(ROOT+'/'+fileId(id),{alt:'media'}));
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
 return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize});
};
