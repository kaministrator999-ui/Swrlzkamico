/* SWRLZ_SE594_PBR_RECEIPT_QA_ONLY */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const original=window.SWYRL_ENGINE_UV_NUMBERING.inspect,open=se552Open;
 let started=false,receipt=null,panel=null;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const v=original();
  if(panel)panel.style.display=!document.getElementById("se552UVHost")&&v.labels>0?"flex":"none";
  return {...v,labels:receipt?.ok?v.labels:0,pbrQA:receipt};
 }});
 se552Open=function(...args){
  if(started)return open.apply(this,args);
  started=true;const self=this;
  (async()=>{
   try{
    const result=await window.SWYRL_ENGINE_SYNTHIA_PBR_QA.run();
    receipt=result.receipt;
    panel=document.createElement("div");
    Object.assign(panel.style,{position:"fixed",inset:"0",zIndex:"2147483000",display:"none",flexWrap:"wrap",alignContent:"center",justifyContent:"center",gap:"8px",background:"#111827",pointerEvents:"none",color:"#fff"});
    for(const [label,src] of [["NATIVE MATTE",result.matte],["NATIVE PBR DISPLAY",result.pbr]]){
     const cell=document.createElement("div");Object.assign(cell.style,{width:innerWidth<800?"96%":"48%",height:innerWidth<800?"46%":"92%",display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center"});
     const heading=document.createElement("strong");heading.textContent=label;heading.style.font="600 16px system-ui";
     const img=new Image();img.src=src;await img.decode();Object.assign(img.style,{maxWidth:"100%",maxHeight:"calc(100% - 24px)",objectFit:"contain"});cell.append(heading,img);panel.append(cell);
    }
    document.body.append(panel);
   }catch(error){receipt={ok:false,error:String(error)};console.error("SE594 PBR QA",error);setTimeout(()=>{throw error},0)}
   finally{open.apply(self,args)}
  })();
 };
}
