/* SWRLZ_FILE_MENU_QA_ONLY -- never deploy. */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 const se578PriorInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect,se578PriorOpen=se552Open;
 let se578Result=null,se578Started=false,se578Show=false;
 const se578Wait=ms=>new Promise(r=>setTimeout(r,ms));
 const se578Assert=(v,m)=>{if(!v)throw Error('File menu QA: '+m)};
 const se578Raw=__FILE_MENU_MODEL__;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
   const v=se578PriorInspect();
   const menu=document.getElementById('seAtelierExportMenu');
   if(se578Show&&menu&&!document.getElementById('se552UVHost')&&v.labels>0){menu.open=true;se578Show=false}
   return {...v,labels:se578Result?v.labels:0,fileMenuQA:se578Result};
 }});
 async function se578Review(){
  const saved=structuredClone(model());
  try{
   const menu=document.getElementById('seAtelierExportMenu'),input=document.getElementById('modelAtelierImportFile');
   se578Assert(menu&&input,'native menu or input missing');
   menu.querySelector('summary').click();await se578Wait(150);
   const button=document.getElementById('se578ImportModel'),box=menu.querySelector('.se-export-options'),r=box.getBoundingClientRect(),br=button?.getBoundingClientRect();
   se578Assert(menu.open&&button&&box.firstElementChild===button,'import not first visible action');
   se578Assert(r.left>=-1&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight+1&&r.width>100,'menu clipped '+JSON.stringify(r.toJSON()));
   se578Assert(br.width>0&&br.height>0&&br.left>=0&&br.right<=innerWidth,'import action clipped');
   let picked=false;
   input.addEventListener('click',e=>{
    e.preventDefault();picked=true;
    const transfer=new DataTransfer();transfer.items.add(new File([JSON.stringify(se578Raw)],'Prism-Sentinel.model.json',{type:'application/json'}));
    input.files=transfer.files;input.dispatchEvent(new Event('change',{bubbles:true}));
   },{once:true});
   button.click();
   for(let i=0;i<100&&model()?.parts?.[0]?.id!=='sentinel-shell';i++)await se578Wait(50);
   se578Assert(picked,'native picker was not invoked');
   se578Assert(model()?.parts?.length===3&&model().parts[0].id==='sentinel-shell','native change handler did not import');
   se578Assert(JSON.stringify(model().parts[0].topologyMesh)===JSON.stringify(se578Raw.model.parts[0].topologyMesh),'import geometry differs');
   se578Assert(JSON.stringify(model().rigging)===JSON.stringify(se578Raw.model.rigging),'rig differs');
   se578Assert(model().parts[0].uvPaintPNG===se578Raw.model.parts[0].uvPaintPNG,'paint differs');
   se578Result={ok:true,menuBounds:r.toJSON(),viewport:[innerWidth,innerHeight],importActionVisible:true,nativePickerInvoked:true,nativeInputChangeImported:true,parts:3};
  }catch(e){se578Result={ok:false,error:String(e)}}
  finally{
   try{
    await importJSON(new File([JSON.stringify({schema:'swyrl-model-atelier-v1',model:saved})],'restore.model.json',{type:'application/json'}));
    const list=document.getElementById('modelAtelierParts');list.value=saved.parts[0].id;list.dispatchEvent(new Event('change',{bubbles:true}));
    se578PriorOpen();se578Show=true;
   }catch(e){se578Result={ok:false,error:'restore '+String(e),prior:se578Result}}
  }
 }
 se552Open=function(){if(se578Started)return se578PriorOpen();se578Started=true;se578Review()};
}
