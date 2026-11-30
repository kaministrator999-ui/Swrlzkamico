/* SWRLZ_SE604_RIG_RECEIPT_QA_ONLY */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const original=window.SWYRL_ENGINE_UV_NUMBERING.inspect,open=se552Open;
 let started=false,receipt=null,panel=null;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const v=original();
  if(panel)panel.style.display=!document.getElementById("se552UVHost")&&v.labels>0?"flex":"none";
  return {...v,labels:receipt?.ok?v.labels:0,animationQA:receipt};
 }});
 se552Open=function(...args){
  if(started)return open.apply(this,args);
  started=true;const self=this;
  (async()=>{
   try{
    const result=await window.SWYRL_ENGINE_SYNTHIA_ANIMATION_QA.run();receipt=result.receipt;
    panel=document.createElement("div");Object.assign(panel.style,{position:"fixed",inset:"0",zIndex:"2147483000",display:"none",flexWrap:"wrap",alignContent:"center",justifyContent:"center",gap:"4px",background:"#111827",pointerEvents:"none",color:"#fff"});
    for(const shot of result.shots){
     const cell=document.createElement("div");Object.assign(cell.style,{width:innerWidth<800?"48%":"24%",height:innerWidth<800?"15.8%":"32%",display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center"});
     const heading=document.createElement("strong");heading.textContent=shot.label;heading.style.font="600 "+(innerWidth<800?9:16)+"px system-ui";const img=new Image();img.src=shot.image;await img.decode();Object.assign(img.style,{maxWidth:"100%",maxHeight:"calc(100% - 22px)",objectFit:"contain"});cell.append(heading,img);panel.append(cell);
    }
    document.body.append(panel);
   }catch(e){receipt={ok:false,error:String(e)};console.error("SE604 ANIMATION QA",e);setTimeout(()=>{throw e},0)}
   finally{open.apply(self,args)}
  })();
 };
}
