
/* SE565_TEXTURED_STARTER_OPEN: card completion includes material decode. */
let se565StarterBusy=false;
const se565StarterBase=se554Open;
se554Open=async function(force=false){
 if(se565StarterBusy)return false;
 se565StarterBusy=true;
 try{
  const ok=await se565StarterBase(force);if(!ok)return false;
  const show=window.SWYRL_ENGINE_TEXTURED_STARTER_DISPLAY?.show;
  if(!show||!await show())throw Error('Native material could not be displayed');
  toast('Clean Topology Humanoid · authored texture loaded');
  return true;
 }catch(e){console.error('Textured humanoid starter',e);toast('Humanoid material unavailable: '+String(e?.message||e).slice(0,120));return false;}
 finally{se565StarterBusy=false;}
};
const se565StarterAPI=window.SWYRL_ENGINE_CLEAN_TOPOLOGY;
window.SWYRL_ENGINE_CLEAN_TOPOLOGY=Object.freeze({...se565StarterAPI,open:se554Open,status:()=>{const s=se565StarterAPI.status();return {...s,busy:se565StarterBusy||s.busy};}});
/* SE565_TEXTURED_STARTER_OPEN_END */
