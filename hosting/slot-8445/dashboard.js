'use strict';const el=id=>document.getElementById(id),put=(id,v)=>el(id).textContent=v;const size=n=>Number.isFinite(n)?(n/1073741824).toFixed(1)+' GiB':'Unavailable';const rate=n=>Number.isFinite(n)?(n/1024).toFixed(1)+' KiB/s':'Sampling…';const pct=n=>Number.isFinite(n)?n.toFixed(1)+'%':'—';let history=[],range=300,busy=false,lastHistory=0;function meter(id,n){el(id).style.width=Number.isFinite(n)?Math.min(100,Math.max(0,n))+'%':'0';el(id).classList.toggle('warn',n>=85);const ring=el(id).parentElement;if(ring.classList.contains('radial')){ring.style.setProperty('--progress',Number.isFinite(n)?Math.min(100,Math.max(0,n))+'%':'0%');ring.classList.toggle('warning',n>=85)}}function rows(id,entries){const host=el(id);host.replaceChildren();for(const [label,value] of entries){const row=document.createElement('div'),dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=value??'Unavailable';row.append(dt,dd);host.append(row)}}function series(id,key){el(id).setAttribute('points',history.filter(x=>Number.isFinite(x[key])).map(x=>((x.t*1000-Date.now()+range*1000)/(range*1000)*600).toFixed(1)+','+(180-x[key]*1.7).toFixed(1)).join(' '))}async function update(){if(busy)return;busy=true;el("refresh").disabled=true;try{const res=await fetch('/api/metrics',{cache:'no-store',signal:AbortSignal.timeout(8000)});if(!res.ok)throw Error('HTTP '+res.status);const d=await res.json();if(Date.now()-d.timestamp*1000>20000)throw Error('Stale sample');put('connection','● Live');el('connection').className='status good';put('cpu',pct(d.cpu));put('ram',pct(d.memory.percent));put('disk',pct(d.disk.percent));meter('cpuBar',d.cpu);meter('ramBar',d.memory.percent);meter('diskBar',d.disk.percent);put('cpuNote',d.spec.cores+' logical CPUs');put('ramNote',size(d.memory.used)+' / '+size(d.memory.total));put('diskNote',size(d.disk.available)+' available');const sec=d.uptime;put('uptime',Math.floor(sec/86400)+'d '+Math.floor(sec%86400/3600)+'h');put('load','Load: '+d.load.map(n=>n.toFixed(2)).join(' / '));rows('specs',[['CPU',d.spec.cpu],['Logical CPUs',d.spec.cores],['Memory',size(d.memory.total)],['Root filesystem (reported)',size(d.disk.total)],['Operating system',d.spec.os],['Architecture',d.spec.arch]]);rows('extra',[['Receive',rate(d.network.rx)],['Transmit',rate(d.network.tx)],['Swap used',size(d.swap.used)+' / '+size(d.swap.total)],['Swap read',rate(d.swap.in_per_second)],['Swap write',rate(d.swap.out_per_second)],['Disk used',size(d.disk.used)],['Memory available',size(d.memory.available)]]);const s=el('services');s.replaceChildren();for(const item of d.services){const row=document.createElement('div'),name=document.createElement('span'),status=document.createElement('b');name.textContent=item.name;status.textContent=item.state+' · '+item.latency_ms+' ms';status.className=['Healthy','Protected'].includes(item.state)?'ok':'failed';row.append(name,status);s.append(row)}rows('releaseInfo',[['Revision',d.revision||'Unavailable'],['Slot','8445'],['Transport','Protected HTTPS'],['Access','Read only']]);renderDetails(d);renderSummary(d);if(Date.now()-lastHistory>15000)await loadHistory();put('updated','Sample: '+new Date(d.timestamp*1000).toLocaleTimeString())}catch(e){put('connection','● Data unavailable');el('connection').className='status bad';put('updated','Last displayed values may be stale')}finally{busy=false;el("refresh").disabled=false}}function renderDetails(d){const cores=el('cores');cores.replaceChildren();for(const [key,v] of Object.entries(d.cores||{})){const item=document.createElement('div'),label=document.createElement('span'),value=document.createElement('strong'),track=document.createElement('div'),bar=document.createElement('i');item.className='coreItem';label.textContent=key.toUpperCase();value.textContent=pct(v);track.className='meter';bar.style.width=Number.isFinite(v)?v+'%':'0';bar.classList.toggle('warn',v>=85);track.append(bar);item.append(label,value,track);cores.append(item)}const alerts=[];for(const [name,v] of [['CPU',d.cpu],['Memory',d.memory.percent],['Storage',d.disk.percent],['Swap',d.swap.percent]])if(v>=85)alerts.push([name,pct(v)+' used']);for(const s of d.services)if(!['Healthy','Protected'].includes(s.state))alerts.push([s.name,s.state]);const a=el('alerts');a.replaceChildren();for(const [label,value] of alerts.length?alerts:[['Resource checks','No threshold warnings']]){const row=document.createElement('div'),name=document.createElement('span'),val=document.createElement('b');name.textContent=label;val.textContent=value;val.className=alerts.length?'warnText':'ok';row.append(name,val);a.append(row)}const w=el('workloads');w.replaceChildren();for(const item of d.workloads||[]){const row=document.createElement('div'),name=document.createElement('span'),value=document.createElement('b');name.textContent=item.name;value.textContent=item.count?size(item.rss)+' · '+item.count+' proc'+(Number.isFinite(item.cpu_cores)?' · '+item.cpu_cores.toFixed(1)+' CPU cores':''):'Not observed';row.append(name,value);w.append(row)}const i=d.inference||{},c=i.coder||{},v=i.vision||{},lv=i.last_vision||{},lt=i.last_text||{},reported=lt.modelReported||{};const ms=x=>Number.isFinite(x)?(x/1000).toFixed(2)+' s':'Not measured';const tok=x=>Number.isFinite(x)?x.toFixed(2)+' tok/s':'Not exposed';rows('runtime',[['Shared inference slot',i.active_model==='vision'?'4B Vision':i.active_model==='text'?'Text model':i.active_model==='vision-prewarm'?'Vision prewarming':i.active_model?'Busy':'Idle'],['30B generation rate (live)',tok(c.tokens_per_second)],['30B active / queued',c.active_requests===undefined?'Not exposed':c.active_requests+' / '+(c.queued_requests??'—')],['4B residency',i.vision_ready?'Resident · prewarmed':'Not confirmed ready'],['4B generation rate (live)',tok(v.tokens_per_second)],['4B active / queued',v.active_requests===undefined?'Not exposed':v.active_requests+' / '+(v.queued_requests??'—')],['Last vision · acquire',ms(lv.modelAcquireMs)],['Last vision · queue',ms(lv.cpuQueueWaitMs)],['Last vision · first token',ms(lv.firstTokenLatencyMs)],['Last vision · prefill incl. image',ms(lv.prefillMs)],['Last vision · total',ms(lv.totalMs)],['Last vision · generation rate',tok(lv.tokensPerSecond)],['Last text · first response',ms(lt.firstTextMs)],['Last text · queue',ms(lt.queueMs)],['Last text · total',ms(lt.responseMs)],['Last text · model-reported rate',tok(reported.tokensPerSecond)],['Chromium processes',(d.workloads||[]).find(x=>x.name==='Chromium')?.count??'Unavailable'],['Engineering task queue','Not instrumented'],['Chromium sessions','Not instrumented']])}
async function loadHistory(){const requested=range;try{const res=await fetch('/api/history?seconds='+requested,{cache:'no-store',signal:AbortSignal.timeout(6000)});if(!res.ok)throw Error('History unavailable');const d=await res.json();if(requested!==range)return;history=d.points;series('cpuLine','cpu');series('ramLine','ram');rows('peaks',[['Peak CPU',pct(d.peaks.cpu)],['Peak RAM',pct(d.peaks.ram)],['Peak disk',pct(d.peaks.disk)],['Recorded samples',d.peaks.samples]]);lastHistory=Date.now()}catch(e){if(requested===range)rows('peaks',[['History','Unavailable']])}}
document.querySelectorAll('[data-range]').forEach(b=>b.addEventListener('click',()=>{range=Number(b.dataset.range);document.querySelectorAll('[data-range]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));put('historyStart',range===300?'5 min ago':range===86400?'24h ago':'7 days ago');history=[];series('cpuLine','cpu');series('ramLine','ram');lastHistory=0;loadHistory()}));
el('refresh').addEventListener('click',()=>{lastHistory=0;update()});update();setInterval(()=>{if(!document.hidden)update()},5000);
function renderSummary(d){const services=d.services||[];const healthy=services.filter(s=>['Healthy','Protected'].includes(s.state)).length;const warnings=[d.cpu,d.memory.percent,d.disk.percent,d.swap.percent].filter(v=>Number.isFinite(v)&&v>=85).length+services.length-healthy;rows('overviewSummary',[['Service checks',healthy+' / '+services.length+' nominal'],['Resource warnings',warnings],['Memory available',size(d.memory.available)],['Load (1 minute)',d.load[0].toFixed(2)]])}
const links=[...document.querySelectorAll('nav a[data-nav]')],views=[...document.querySelectorAll('.opsView')];
function selectNav(resetScroll=false){const requested=location.hash.slice(1),active=views.some(v=>v.dataset.view===requested)?requested:'overview';views.forEach(v=>{v.hidden=v.dataset.view!==active});links.forEach(a=>{if(a.dataset.nav===active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});if(resetScroll)window.scrollTo(0,0)}
document.querySelectorAll('[data-nav]').forEach(a=>a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button!==0)return;e.preventDefault();const hash='#'+a.dataset.nav;if(location.hash!==hash)window.history.pushState(null,'',hash);selectNav(true)}));
window.addEventListener('popstate',()=>selectNav(true));window.addEventListener('hashchange',()=>selectNav(true));selectNav();

let deploymentsBusy=false,deploymentsFetched=0;
function actionNode(tag,cls,value){const n=document.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=value;return n}
function renderDeployments(d){
 const state=el('deploymentStatus'),runs=Array.isArray(d.runs)?d.runs:[];
 const age=d.fetched_at?Math.max(0,Math.round(Date.now()/1000-d.fetched_at)):null;
 state.textContent=d.state==='live'&&age!==null&&age<400?'● Live feed':d.state==='loading'?'Connecting…':d.fetched_at?'● Stale feed':'● Feed unavailable';
 state.className='status '+(state.textContent==='● Live feed'?'good':'bad');
 rows('deploymentCounts',[['Running · recent window',runs.filter(r=>r.status==='in_progress').length],['Queued / waiting · recent window',runs.filter(r=>['queued','waiting','requested','pending'].includes(r.status)).length],['Failed · recent window',runs.filter(r=>r.status==='completed'&&['failure','timed_out','startup_failure'].includes(r.conclusion)).length],['Last source refresh',d.fetched_at?new Date(d.fetched_at*1000).toLocaleTimeString():'Not received']]);
 const host=el('deploymentRuns');host.replaceChildren();
 const ordered=[...runs].sort((a,b)=>Number(a.status==='completed')-Number(b.status==='completed'));
 for(const r of ordered.slice(0,20)){
  if(!Number.isSafeInteger(r.id)||r.id<=0)continue;
  const card=actionNode('div','deploymentRun'),head=actionNode('div','deploymentHead'),title=actionNode('a','deploymentTitle',r.name||'Workflow'),status=actionNode('span','deploymentState',r.status==='completed'?(r.conclusion||'completed'):r.status.replaceAll('_',' '));
  title.href='https://github.com/kaministrator999-ui/Swrlzkamico/actions/runs/'+r.id;title.target='_blank';title.rel='noopener noreferrer';
  status.classList.add(r.conclusion==='success'?'done':r.status==='completed'?'ended':'active');
  head.append(title,status);card.append(head,actionNode('div','muted',r.component+' · '+(r.sha||'unknown revision')+' · #'+r.id));
  if(Array.isArray(r.jobs))for(const j of r.jobs){
   const steps=Array.isArray(j.steps)?j.steps:[],completed=steps.filter(s=>s.status==='completed').length;
   const line=actionNode('div','jobProgress'),current=steps.find(s=>s.status==='in_progress');
   line.append(actionNode('span','',j.name+' · '+completed+'/'+steps.length+' steps'+(current?' · '+current.name:'')));
   if(steps.length){const track=actionNode('progress');track.max=steps.length;track.value=completed;line.append(track)}
   card.append(line);
  }
  host.append(card);
 }
 if(!host.children.length)host.append(actionNode('p','muted',d.state==='live'?'No OVH workflows in the recent window.':'No workflow snapshot available.'));
}
async function loadDeployments(force=false){
 if(deploymentsBusy||(!force&&Date.now()-deploymentsFetched<10000))return;
 deploymentsBusy=true;
 try{const r=await fetch('/api/deployments',{cache:'no-store',signal:AbortSignal.timeout(6000)});if(!r.ok)throw Error('Feed unavailable');renderDeployments(await r.json());deploymentsFetched=Date.now()}
 catch(e){el('deploymentStatus').textContent='● Feed unavailable';el('deploymentStatus').className='status bad'}
 finally{deploymentsBusy=false}
}
document.querySelectorAll('[data-nav="release"]').forEach(a=>a.addEventListener('click',()=>loadDeployments(true)));
el('refresh').addEventListener('click',()=>{if(!el('view-release').hidden)loadDeployments(true)});
setInterval(()=>{if(!document.hidden&&!el('view-release').hidden)loadDeployments()},10000);
if(!el('view-release').hidden)loadDeployments(true);

/* OVH_OWNER_INFERENCE_CONTROL_V2: no token persistence; owner-authorized POST only. */
let controlAvailable=false,controlPending=false;
async function loadOwnerControl(){
 try{
  const r=await fetch('/api/control/status',{cache:'no-store',signal:AbortSignal.timeout(5000)});
  if(!r.ok)throw Error('Status unavailable');
  const d=await r.json(),st=d.state||{};
  rows('controlStatus',[['Service',d.service],['Systemd',st.ActiveState||'unknown'],['Owner grant',d.configured?'Restricted broker reachable':'Not provisioned'],['Restart policy',d.restartPolicy]]);
  controlAvailable=d.configured===true;
  el('controlRestart').disabled=!controlAvailable||controlPending;
  if(!controlAvailable)put('controlMessage','Read-only: administrator must provision the restricted root broker and owner token.');
 }catch(e){controlAvailable=false;el('controlRestart').disabled=true;put('controlMessage','Service control status unavailable; no action possible.')}
}
el('controlRestart').addEventListener('click',async()=>{
 if(controlPending||!controlAvailable)return;
 const token=el('controlToken').value;
 if(!token){put('controlMessage','Enter owner control token.');return}
 if(!confirm('Restart swrlz-inference.service only if idle? This may reload the 30B model.'))return;
 controlPending=true;el('controlRestart').disabled=true;put('controlMessage','Checking idle state and loading model…');
 try{
  const r=await fetch('/api/control/restart',{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json','X-SWRLZ-Control-Token':token},body:'{}',signal:AbortSignal.timeout(755000)});
  const d=await r.json();
  if(!r.ok)throw Error(d.error+(d.reason?' · '+d.reason:''));
  put('controlMessage',d.message||'Restart completed; verify model health.');
  update();
 }catch(e){put('controlMessage','No verified restart: '+e.message)}
 finally{controlPending=false;el('controlToken').value='';await loadOwnerControl()}
});
document.querySelectorAll('[data-nav="workload"]').forEach(a=>a.addEventListener('click',loadOwnerControl));
loadOwnerControl();


;(() => {
  const init = () => {
    const model = document.getElementById("tuningModel");
    if (!model) return;
    const form = document.getElementById("tuningForm"), profiles = document.getElementById("tuningProfiles");
    const message = document.getElementById("tuningMessage"), history = document.getElementById("tuningHistory");
    let catalog = [], selections = {}, epoch = 0, busy = false, actions = [], factoryValues = {};
    const runtimeStatus=document.createElement("p"); message.after(runtimeStatus);
    const refreshStatus=document.createElement("button"); refreshStatus.type="button"; refreshStatus.textContent="Refresh runtime status"; runtimeStatus.after(refreshStatus);
    refreshStatus.addEventListener("click",()=>refresh(true));
    const apply = document.getElementById('tuningApply'), factory = document.getElementById('tuningFactory'), rollback = document.getElementById('tuningRollback');
    const benchmark=document.getElementById('tuningBenchmark');
    const baseline=document.createElement("button");
    baseline.type="button";baseline.textContent="Set comparison baseline";baseline.disabled=true;
    benchmark.after(baseline);
    baseline.addEventListener("click",async()=>{
      if(busy||!profiles.value)return;
      busy=true;controls();
      try{
        const r=await fetch("/api/tuning/"+model.value+"/baseline",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({config_id:profiles.value})});
        if(!r.ok)throw Error("Baseline selection failed");
        await refresh();message.textContent="Comparison baseline saved.";
      }catch(e){message.textContent=e.message;}finally{busy=false;controls();}
    });
    function controls() { baseline.disabled=busy||!profiles.value; const off=busy || !actions.includes(model.value==='coder'?'apply_tuning':'authorize_vision'); apply.disabled=off || !profiles.value; benchmark.disabled=busy || model.value!=='coder' || !actions.includes('benchmark') || !profiles.value; factory.disabled=off || !selections.factory; rollback.disabled=off || !selections.previous; }
    const fields = Array.from(form.querySelectorAll("input[name]"));
    function fill(settings) {
      for (const input of fields) {
        input.disabled=model.value==="vision" && ["ram_mib","swap_mib"].includes(input.name);
        input.value = settings[input.name] ?? "";
        input.placeholder = factoryValues[input.name] == null ? "Inherited / unknown" : String(factoryValues[input.name]);
      }
    }
    async function refresh(preserve=false) {
      const current = ++epoch, selectedModel = model.value, selectedId=profiles.value;
      try {
        const response = await fetch("/api/tuning/" + selectedModel, {cache:"no-store"});
        if (!response.ok) throw Error("Catalog unavailable");
        const data = await response.json();
        const status=await fetch("/api/control/status",{cache:"no-store"});
        const capabilities=status.ok?await status.json():{};
        if (current !== epoch) return;
        catalog = data.configurations; selections = data.selections; actions=capabilities.actions||[]; factoryValues=data.runtime?.factory_values||{};
        profiles.replaceChildren(new Option("New profile",""));
        for (const item of catalog) {
          const labels = Object.entries(data.selections).filter(([,id]) => id === item.id).map(([kind]) => kind==="high_memory"?"High Memory 3× (host capped)":kind==="factory"?"Factory":kind);
          profiles.add(new Option(item.id.slice(0,12) + (labels.length ? " · " + labels.join(", ") : ""),item.id));
        }
        profiles.value = preserve && catalog.some(x=>x.id===selectedId)?selectedId:data.selections.staged || data.selections.factory || "";
        if(!preserve) fill(catalog.find(x => x.id === profiles.value)?.settings || {});
        else for(const input of fields) input.placeholder=String(factoryValues[input.name] ?? "Inherited / unknown");
        runtimeStatus.textContent=selectedModel==="vision"?"Vision runtime: "+(data.runtime?.status||"unknown")+(data.runtime?.config_id?" · "+data.runtime.config_id.slice(0,12):""):(data.runtime?.memory_target_mib ? "RAM experiment: "+data.runtime.memory_target_mib+" MiB (requested "+data.runtime.memory_requested_mib+" MiB)"+(data.runtime?.memory_basis?" · "+data.runtime.memory_basis:"") : "3× profile requires verified factory RAM usage or limit and available host capacity.");
        history.replaceChildren();
        for (const run of data.history) {
          const line = document.createElement("p");
          const speed = run.metrics.generation_tokens_per_second;
          const prefill = run.metrics.prompt_tokens_per_second;
          line.textContent = new Date(run.created*1000).toLocaleString() + " · " + run.config_id.slice(0,12) + " · " + run.status + " · generation " + (speed == null ? "—" : speed.toFixed(2)) + " tok/s · prompt " + (prefill == null ? "—" : prefill.toFixed(2)) + " tok/s";
          const m=run.metrics; line.textContent += " · RAM "+(m.max_sampled_ram_used_bytes==null?"—":(m.max_sampled_ram_used_bytes/1073741824).toFixed(2)+" GiB")+" · swap "+(m.max_sampled_swap_used_bytes==null?"—":(m.max_sampled_swap_used_bytes/1073741824).toFixed(2)+" GiB"); history.append(line);
        }
        if (!data.history.length) history.textContent = "No benchmark results yet.";
        const latest=new Map();
        for(const run of data.history) if(run.status==="completed" && !latest.has(run.config_id)) latest.set(run.config_id,run);
        const comparison=document.createElement("table");
        const headings=comparison.insertRow();
        for(const name of ["Profile","Generation tok/s","Prompt tok/s","Peak host swap GiB","Generation vs baseline"]) headings.insertCell().textContent=name;
        for(const run of latest.values()){
          const row=comparison.insertRow(), m=run.metrics, b=latest.get(selections.baseline); const speed=b?.suite===run.suite?b.metrics.generation_tokens_per_second:null;
          for(const value of [run.config_id.slice(0,12),m.generation_tokens_per_second?.toFixed(2),m.prompt_tokens_per_second?.toFixed(2),m.max_sampled_swap_used_bytes==null?null:(m.max_sampled_swap_used_bytes/1073741824).toFixed(2),speed>0&&m.generation_tokens_per_second!=null?((m.generation_tokens_per_second/speed-1)*100).toFixed(1)+"%":null]) row.insertCell().textContent=value??"—";
        }
        if(latest.size) history.prepend(comparison);
        controls();
      } catch (error) { if (current === epoch) message.textContent = error.message; }
    }
    model.addEventListener("change", () => { catalog=[]; selections={}; actions=[]; factoryValues={}; runtimeStatus.textContent=""; profiles.replaceChildren(new Option("New profile","")); fill({}); controls(); refresh(); });
    profiles.addEventListener("change", () => {fill(catalog.find(x => x.id === profiles.value)?.settings || {}); controls();});
    async function activate(id, test=false) {
      if (busy || !id || (test && model.value!=="coder")) return;
      const selectedModel=model.value;
      const token=document.getElementById("controlToken").value;
      if (!token) {message.textContent="Enter the owner control token above.";return;}
      if (!window.confirm((test?"Benchmark running configuration ":"Apply and restart configuration ")+id.slice(0,12)+"?")) return;
      busy=true; controls(); message.textContent=test?"Running protected benchmark…":"Loading model / verifying configuration… (up to 10 minutes; rollback may take longer)";
      try {
        const response=await fetch("/api/tuning/"+selectedModel+"/"+(test?"benchmark":"apply"),{method:"POST",headers:{"Content-Type":"application/json","X-SWRLZ-Control-Token":token},body:JSON.stringify({config_id:id})});
        const result=await response.json();
        if (!response.ok || !result.ok) throw Error(result.error || "Application failed");
        message.textContent=test?"Benchmark recorded.":result.status==="queued"?"Vision configuration queued; scheduler will apply when idle.":"Broker confirmed application.";
        await refresh();
      } catch(error) {message.textContent=error.message;}
      finally {busy=false;document.getElementById("controlToken").value="";controls();}
    }
    apply.addEventListener("click",()=>activate(profiles.value));
    benchmark.addEventListener("click",()=>activate(profiles.value,true));
    factory.addEventListener("click",()=>activate(selections.factory));
    rollback.addEventListener("click",()=>activate(selections.previous));
    document.getElementById("tuningClear").addEventListener("click", () => { profiles.value=""; fill({}); controls(); });
    form.addEventListener("submit", async event => {
      event.preventDefault();
      const selectedModel=model.value, settings={};
      for (const input of fields) if (!input.disabled && input.value !== "") settings[input.name]=Number(input.value);
      const submit=form.querySelector('button[type="submit"]');
      submit.disabled=true;
      try {
        const response=await fetch("/api/tuning/"+selectedModel,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({settings})});
        const result=await response.json();
        if (!response.ok || !result.ok) throw Error(result.error || "Save failed");
        message.textContent="Profile staged. Live inference unchanged.";
        if (model.value===selectedModel) await refresh();
      } catch(error) { message.textContent=error.message; }
      finally { submit.disabled=false; }
    });
    refresh();
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",init); else init();
})();
