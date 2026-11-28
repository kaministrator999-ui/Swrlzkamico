
/* SWRLZ_TEXTURE_QA_ONLY */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 const se564OriginalInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
 let se564Receipt=null,se564Started=false;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const value=se564OriginalInspect();
  return {...value,labels:se564Receipt?.ok?value.labels:0,textureQA:se564Receipt};
 }});
 const se564Require=(v,m)=>{if(!v)throw Error('Textured starter QA: '+m);};
 const se564Pause=ms=>new Promise(r=>setTimeout(r,ms));
 const se564Hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b))).map(x=>x.toString(16).padStart(2,'0')).join('');
 async function se564Verify(){
  const t=se551Target();se564Require(t?.part?.id==='clean-topology-humanoid-base','Wrong target');
  const p=t.part,g=t.mesh.geometry,uv=g.getAttribute('uv'),data=p.uvPaintPNG;
  se564Require(data?.startsWith('data:image/png;base64,'),'Texture not loaded from starter');
  const bytes=Uint8Array.from(atob(data.split(',')[1]),c=>c.charCodeAt(0));
  se564Require(await se564Hash(bytes)==='__TEXTURE_SHA256__','Loaded PNG differs from user texture');
  se564Require(p.uvPaintSourceW===1536&&p.uvPaintSourceH===1536,'Source dimensions not preserved');
  se564Require(uv.count*2===p.topologyMesh.uvs.length,'UV count mismatch');
  for(let i=0;i<uv.count;i++)se564Require(Math.abs(uv.getX(i)-p.topologyMesh.uvs[i*2])<1e-6&&Math.abs(uv.getY(i)-p.topologyMesh.uvs[i*2+1])<1e-6,'GPU UV differs');
  const img=new Image();img.src=data;await img.decode();
  se564Require(img.width===1536&&img.height===1536,'Decoded dimensions mismatch');
  const canvas=document.createElement('canvas');canvas.width=canvas.height=1536;
  const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);
  const expected=ctx.getImageData(0,0,1536,1536).data;
  let map=null;
  for(let i=0;i<80;i++){
   const t=se551Target(),mat=t?.mesh?.userData?.se455OriginalMaterial||t?.mesh?.material;
   map=mat?.map;if(map?.image?.width===1536&&map?.image?.height===1536)break;
   await se564Pause(100);
  }
  se564Require(map?.image?.width===1536&&map?.image?.height===1536,'Native material did not load full texture');
  se564Require(map.offset.x===0&&map.offset.y===0&&map.repeat.x===1&&map.repeat.y===1,'Texture transformed');
  ctx.clearRect(0,0,1536,1536);ctx.drawImage(map.image,0,0);
  const actual=ctx.getImageData(0,0,1536,1536).data;
  let maxError=0,samples=0;
  for(let k=0;k<actual.length;k+=4*97){for(let c=0;c<4;c++)maxError=Math.max(maxError,Math.abs(actual[k+c]-expected[k+c]));samples++;}
  se564Require(maxError===0,'Native texture differs from original PNG: '+maxError);
  const host=se552Portal?.host;
  se564Require(host,'Expanded editor absent');
  se561SetPreview('texture');
  // Native texture-only preview must be captured instead of diagnostic colors.
  await se564Pause(400);
  return {ok:true,textureSha256:await se564Hash(bytes),width:img.width,height:img.height,samples,maxError,uvsPreserved:true,offset:[0,0],repeat:[1,1]};
 }
 const se564Open=se552Open;
 se552Open=function(){
  se564Open();
  if(se564Started)return;se564Started=true;
  se564Verify().then(r=>{se564Receipt=r;se560Feedback('User texture verified · '+r.width+' × '+r.height+' · '+r.samples+' pixel samples · exact UVs');}).catch(e=>{se564Receipt={ok:false,error:String(e)};se560Feedback(String(e));setTimeout(()=>{throw e},0);});
 };
}
