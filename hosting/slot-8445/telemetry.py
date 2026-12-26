#!/usr/bin/env python3
"""Fixed, read-only Linux telemetry API and allowlisted static assets."""
import fcntl, json, math, os, platform, shutil, ssl, stat, sys, threading, time, urllib.request, urllib.error, sqlite3, re, secrets
from urllib.parse import urlsplit
import service_control
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
def fields(path):
    return Path(path).read_text().splitlines()
def cpu_times():
    result={}
    for row in fields('/proc/stat'):
        parts=row.split()
        if not parts or not re.fullmatch(r'cpu[0-9]*',parts[0]): continue
        v=list(map(int,parts[1:9]))
        result[parts[0]]=(sum(v),v[3]+v[4])
    return result
def cpu_percent(new,old):
    delta=new[0]-old[0]
    return round(100*max(0,min(delta,delta-(new[1]-old[1])))/delta,1) if delta>0 else None
MODEL_CACHE=Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
PROC_LAST={}
PROC_AT=None
def processes():
    global PROC_LAST,PROC_AT
    groups={k:{"name":k,"count":0,"rss":0,"cpu_cores":None} for k in ("§C chat","§E engine","30B Coder","4B Vision","Other inference","Chromium","Dashboard")}
    now=time.monotonic();current={};cpu={}
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            status=(p/"status").read_text()
            name=next(x.split(":",1)[1].strip() for x in status.splitlines() if x.startswith("Name:")).lower()
            cg=(p/"cgroup").read_text().lower()
            if "chrom" in name:key="Chromium"
            elif name.startswith("llama") or "llama" in cg or "inference" in cg:
                key="Other inference"
                try:
                    a=(p/"cmdline").read_bytes().decode().split("\0")
                    if "16947" in a or "--port=16947" in a:key="30B Coder"
                    elif "qwen3-vl-4b" in a or "16948" in a or "--port=16948" in a:key="4B Vision"
                except (OSError,UnicodeError):pass
            elif "swrlz-chat" in cg:key="§C chat"
            elif "swrlz-engine" in cg:key="§E engine"
            elif "swrlz-hosting-8445" in cg:key="Dashboard"
            else:continue
            m=re.search(r"^VmRSS:\s+(\d+)\s+kB",status,re.M)
            if not m:continue
            groups[key]["count"]+=1;groups[key]["rss"]+=int(m[1])*1024
            try:
                vals=(p/"stat").read_text().rsplit(")",1)[1].split()
                ident=(p.name,vals[19]);ticks=int(vals[11])+int(vals[12]);current[ident]=ticks
                if PROC_AT is not None and ident in PROC_LAST and now>PROC_AT:
                    value=max(0,ticks-PROC_LAST[ident])/os.sysconf("SC_CLK_TCK")/(now-PROC_AT)
                    cpu[key]=cpu.get(key,0)+value
            except (OSError,ValueError,IndexError):pass
        except (OSError,StopIteration,ValueError):continue
    PROC_LAST=current;PROC_AT=now
    for k,v in cpu.items():groups[k]["cpu_cores"]=round(v,2)
    return list(groups.values())
def queue_vision(settings):
    # Publish only a complete private file, never replace an outstanding request.
    limits={"threads":(1,min(32,os.cpu_count() or 1)),"threads_batch":(1,min(32,os.cpu_count() or 1)),"context":(1024,8192),"batch":(1,512),"ubatch":(1,256),"parallel":(1,1)}
    if set(settings)-set(limits) or any(type(v) is not int or not limits[k][0]<=v<=limits[k][1] for k,v in settings.items()) or settings.get("ubatch",256)>settings.get("batch",512):
        raise ValueError("Unsupported Vision settings")
    fd,tmp=tempfile.mkstemp(prefix=".tuning-submit-",dir=MODEL_CACHE)
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(settings,f);f.flush();os.fsync(f.fileno())
        os.link(tmp,MODEL_CACHE/".resident-tuning-pending.json")
    finally:
        os.unlink(tmp)

def private_json(name):
    try:
        fd=os.open(MODEL_CACHE/name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        with os.fdopen(fd,"r") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077:return {}
            value=json.loads(f.read(8192))
        return value if isinstance(value,dict) else {}
    except (OSError,ValueError):return {}
def vision_headers():
    fd=os.open(MODEL_CACHE/".vision-api-key",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"r") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.geteuid() or s.st_mode&0o077:raise ValueError("Invalid key permissions")
        key=f.read(128).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{40,80}",key):raise ValueError("Invalid key")
    return {"Authorization":"Bearer "+key}
def inference_metrics(port=16947):
    try:
        req=urllib.request.Request(f"http://127.0.0.1:{port}/metrics",headers=vision_headers() if port==16948 else {})
        with urllib.request.urlopen(req,timeout=.6) as r:body=r.read(131072).decode()
        out={}
        for key,names in [("tokens_per_second",("predicted_tokens_seconds","tokens_per_second")),("active_requests",("requests_processing",)),("queued_requests",("requests_deferred",))]:
            for metric in names:
                m=re.search(r"^llamacpp:"+metric+r"\s+([0-9.eE+-]+)\s*$",body,re.M)
                if m:
                    v=float(m[1])
                    if math.isfinite(v) and v>=0:out[key]=v
                    break
        return out
    except (OSError,ValueError):return {}
def safe_numbers(value,keys):
    return {k:v for k in keys if isinstance((v:=value.get(k)),(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0}
def inference_details():
    c=inference_metrics(16947);v=inference_metrics(16948)
    ready=private_json(".resident-ready.json")
    vision_ready=False
    if ready.get("prewarmed") is True:
        try:
            with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:16948/health",headers=vision_headers()),timeout=.6) as response:vision_ready=json.load(response).get("status")=="ok"
        except (OSError,ValueError):pass
    active=None
    try:
        fd=os.open(MODEL_CACHE/".cpu-inference.lock",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB);fcntl.flock(fd,fcntl.LOCK_UN)
            except BlockingIOError:
                s=private_json(".cpu-inference-state.json").get("active")
                active=s if s in ("text","vision","vision-prewarm") else "unknown"
        finally:os.close(fd)
    except OSError:pass
    raw=private_json(".last-vision-perf.json")
    last_vision=safe_numbers(raw,("at","cpuQueueWaitMs","modelAcquireMs","firstTokenLatencyMs","inferenceMs","totalMs","completionTokens","prefillMs","decodeMs","tokensPerSecond","minAvailableGiB","rssGiB","cpuCoreEquivalents"))
    last_vision["resident"]=raw.get("resident") is True
    raw=private_json(".last-text-perf.json")
    last_text=safe_numbers(raw,("at","queueMs","firstTextMs","responseMs","admittedMs"))
    last_text["modelReported"]=safe_numbers(raw.get("modelReported") if isinstance(raw.get("modelReported"),dict) else {},("completionTokens","firstTokenLatencyMs","tokensPerSecond","prefillMs","decodeMs","inferenceMs","totalMs"))
    return {**c,"coder":c,"vision":v,"vision_ready":vision_ready,"active_model":active,"last_vision":last_vision,"last_text":last_text}
def swap_counters():
    v=dict(x.split() for x in fields("/proc/vmstat"))
    return tuple(int(v[k])*os.sysconf("SC_PAGE_SIZE") for k in ("pswpin","pswpout"))
def net_times():
    rx=tx=0
    for row in fields('/proc/net/dev')[2:]:
        name, data=row.split(':',1)
        if name.strip()=='lo': continue
        values=list(map(int,data.split()))
        rx+=values[0]; tx+=values[8]
    return rx,tx
def mem():
    return {k.rstrip(':'):int(v)*1024 for k,v,*_ in (r.split() for r in fields('/proc/meminfo'))}
def usage(total,available):
    return {'total':total,'available':available,'used':total-available,'percent':round(100*(total-available)/total,1) if total else 0}
def check(name,url,protected=False):
    start=time.monotonic()
    try:
        opts={'timeout':2}
        if protected: opts['context']=ssl._create_unverified_context() # loopback edge only; not external TLS validation
        with urllib.request.urlopen(url,**opts) as r:
            state='Healthy' if r.status==200 and not protected else 'Unexpected response'
            if name=='AI inference' and json.loads(r.read(4096)).get('status')!='ok': state='Not ready'
    except urllib.error.HTTPError as e:
        state='Healthy' if protected and e.code==401 and 'Basic' in e.headers.get('WWW-Authenticate','') else 'Unavailable'
    except (OSError,ValueError): state='Unavailable'
    return {'name':name,'state':('Protected' if protected and state=='Healthy' else state),'latency_ms':round((time.monotonic()-start)*1000,1)}
LOCK=threading.Lock()
LAST=None
CACHE=None
def sample():
    global LAST,CACHE
    with LOCK:
        now=time.monotonic()
        if CACHE and now-CACHE[0]<2: return CACHE[1]
        ct=cpu_times(); nt=net_times(); sw=swap_counters()
        cpu=rx=tx=swap_in=swap_out=None
        cores={k:None for k in ct if k!="cpu"}
        if LAST:
            then,oldc,oldn,oldsw=LAST
            cpu=cpu_percent(ct["cpu"],oldc["cpu"])
            cores={k:cpu_percent(v,oldc[k]) if k in oldc else None for k,v in ct.items() if k!="cpu"}
            rx=max(0,nt[0]-oldn[0])/(now-then); tx=max(0,nt[1]-oldn[1])/(now-then)
            swap_in=max(0,sw[0]-oldsw[0])/(now-then);swap_out=max(0,sw[1]-oldsw[1])/(now-then)
        LAST=(now,ct,nt,sw)
        m=mem(); disk=shutil.disk_usage('/')
        info=next((r.split(':',1)[1].strip() for r in fields('/proc/cpuinfo') if r.startswith('model name')),platform.machine())
        services=[check('§E protected gateway','https://127.0.0.1/',True),check('§C chat','http://127.0.0.1:8766/'),check('AI inference','http://127.0.0.1:16947/health')]
        d={'revision':ROOT.name if re.fullmatch(r'[0-9a-f]{40}',ROOT.name) else None,'timestamp':time.time(),'cpu':cpu,'cores':cores,'workloads':processes(),'inference':inference_details(),'memory':usage(m['MemTotal'],m['MemAvailable']),'swap':{**usage(m['SwapTotal'],m['SwapFree']),'in_per_second':swap_in,'out_per_second':swap_out},'disk':usage(disk.total,disk.free),'uptime':float(fields('/proc/uptime')[0].split()[0]),'load':os.getloadavg(),'network':{'rx':rx,'tx':tx},'spec':{'cpu':info,'cores':os.cpu_count(),'os':platform.freedesktop_os_release().get('PRETTY_NAME','Linux'),'arch':platform.machine()},'services':services}
        CACHE=(now,d)
        return d
DB=Path.home()/'.local/share/swrlz-hosting/8445/telemetry-history.sqlite3'
DB_LOCK=threading.Lock()
def database():
    DB.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(DB,timeout=3)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('CREATE TABLE IF NOT EXISTS samples (ts INTEGER PRIMARY KEY, cpu REAL, ram REAL, disk REAL)')
    return conn
def record(d):
    with DB_LOCK:
        conn=database()
        try:
            with conn:
                ts=int(d['timestamp'])
                conn.execute('INSERT OR IGNORE INTO samples VALUES (?,?,?,?)',(ts,d['cpu'],d['memory']['percent'],d['disk']['percent']))
                conn.execute('DELETE FROM samples WHERE ts<?',(ts-604800,))
        finally: conn.close()
def history(seconds):
    now=int(time.time()); bucket={300:15,86400:300,604800:1800}[seconds]
    with DB_LOCK:
        conn=database()
        try:
            points=conn.execute('SELECT MAX(ts),AVG(cpu),AVG(ram),AVG(disk) FROM samples WHERE ts>=? GROUP BY CAST(ts/? AS INTEGER) ORDER BY MAX(ts)',(now-seconds,bucket)).fetchall()
            peaks=conn.execute('SELECT MAX(cpu),MAX(ram),MAX(disk),COUNT(*) FROM samples WHERE ts>=?',(now-seconds,)).fetchone()
        finally: conn.close()
    return {'points':[{'t':r[0],'cpu':r[1],'ram':r[2],'disk':r[3]} for r in points],'peaks':dict(zip(('cpu','ram','disk','samples'),peaks))}
def collect_forever():
    while True:
        try: record(sample())
        except Exception as e: print('Telemetry history sample failed:',type(e).__name__,file=sys.stderr,flush=True)
        time.sleep(15)
# Public, credential-free Actions feed. Independent cache avoids blocking telemetry.
ACTIONS_URL="https://api.github.com/repos/kaministrator999-ui/Swrlzkamico/actions/runs"
ACTIONS_LOCK=threading.Lock()
ACTIONS={"state":"loading","fetched_at":None,"runs":[],"window":50}
ACTION_STATES={"queued","in_progress","completed","waiting","requested","pending"}
ACTION_RESULTS={"success","failure","cancelled","skipped","timed_out","action_required","neutral","stale","startup_failure"}
def action_json(url):
    req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"SWRLZ-Cyber-Ops/1","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=7) as response:
        raw=response.read(2097153)
        if len(raw)>2097152:raise ValueError("Response too large")
        return json.loads(raw),int(response.headers.get("X-RateLimit-Remaining","0"))
def action_text(value,limit=140):
    return "".join(c for c in str(value or "") if c.isprintable())[:limit]
def action_runs(payload):
    result=[]
    for r in payload.get("workflow_runs",[])[:50]:
        path=r.get("path","")
        if not isinstance(path,str) or not path.startswith(".github/workflows/ovh-"):continue
        run_id=r.get("id")
        if type(run_id)!=int or run_id<=0:continue
        state=r.get("status");conclusion=r.get("conclusion")
        if state not in ACTION_STATES:continue
        sha=r.get("head_sha","")
        result.append({"id":run_id,"name":action_text(r.get("name")),"component":"§E" if "ovh-engine-" in path else "§C" if "ovh-chat-" in path else "Infrastructure","status":state,"conclusion":conclusion if conclusion in ACTION_RESULTS else None,"sha":sha[:12] if re.fullmatch(r"[0-9a-f]{40}",sha or "") else None,"created_at":action_text(r.get("created_at"),30),"updated_at":action_text(r.get("updated_at"),30)})
    return result
def action_job_progress(payload):
    jobs=[]
    for j in payload.get("jobs",[])[:10]:
        steps=[]
        for s in (j.get("steps") or [])[:40]:
            if s.get("status") in ACTION_STATES:
                steps.append({"name":action_text(s.get("name")),"status":s["status"],"conclusion":s.get("conclusion") if s.get("conclusion") in ACTION_RESULTS else None})
        jobs.append({"name":action_text(j.get("name")),"status":j.get("status") if j.get("status") in ACTION_STATES else "unknown","steps":steps})
    return jobs
def refresh_actions():
    global ACTIONS
    try:
        payload,remaining=action_json(ACTIONS_URL+"?per_page=50")
        runs=action_runs(payload)
        # One detail request per cycle at most; rotate between active runs.
        active=[r for r in runs if r["status"]=="in_progress"]
        if active and remaining>10:
            chosen=active[int(time.time()/180)%len(active)]
            try:
                detail,_=action_json(ACTIONS_URL+"/"+str(chosen["id"])+"/jobs?per_page=10")
                chosen["jobs"]=action_job_progress(detail)
            except (OSError,ValueError,TypeError,KeyError):pass
        with ACTIONS_LOCK:ACTIONS={"state":"live","fetched_at":time.time(),"runs":runs,"window":50}
    except (OSError,ValueError,TypeError,KeyError):
        with ACTIONS_LOCK:ACTIONS={**ACTIONS,"state":"stale" if ACTIONS["fetched_at"] else "unavailable"}
def actions_snapshot():
    with ACTIONS_LOCK:return ACTIONS
def actions_forever():
    while True:
        refresh_actions()
        time.sleep(180)
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/dashboard.js':('dashboard.js','text/javascript; charset=utf-8')}
def tuning_store():
    from tuning_store import Store
    return Store(DB.with_name("inference-tuning.sqlite3"))

class Handler(BaseHTTPRequestHandler):
    def _control_response(self,code,payload):
        data=json.dumps(payload,separators=(",",":"),allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path not in ('/api/control/restart','/api/tuning/coder','/api/tuning/vision','/api/tuning/coder/apply','/api/tuning/coder/benchmark','/api/tuning/coder/baseline','/api/tuning/vision/baseline','/api/tuning/vision/apply'):
            self._control_response(404,{'ok':False,'error':'Unknown control route'});return
        # A POST must originate from this dashboard, not a foreign website.
        origin=self.headers.get('Origin','')
        host=self.headers.get('Host','')
        try: parsed=urlsplit(origin)
        except ValueError:
            self._control_response(403,{'ok':False,'error':'Invalid origin'});return
        if not origin or parsed.scheme not in ('https','http') or parsed.netloc!=host or not host or parsed.path or parsed.query or parsed.fragment or parsed.username:
            self._control_response(403,{'ok':False,'error':'Same-origin request required'});return
        if self.headers.get('Content-Type','').split(';')[0].strip()!='application/json':
            self._control_response(415,{'ok':False,'error':'JSON content type required'});return
        if self.path=='/api/tuning/vision/apply':
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 1<=length<=4096:raise ValueError("Invalid body")
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict) or set(body)!={"config_id"}:raise ValueError("Invalid profile")
                profile=tuning_store().get("vision",body["config_id"])
                code,result=service_control.authorize_vision(self.headers.get('X-SWRLZ-Control-Token',''))
                if code!=200 or result.get("ok") is not True:
                    self._control_response(code,result);return
                queue_vision(profile["settings"])
                self._control_response(202,{"ok":True,"status":"queued","config_id":profile["id"]})
            except FileExistsError:
                self._control_response(409,{"ok":False,"error":"Vision configuration already queued"})
            except (ValueError,TypeError,KeyError):
                self._control_response(400,{"ok":False,"error":"Invalid Vision configuration"})
            except (OSError,sqlite3.Error):
                self._control_response(503,{"ok":False,"error":"Vision queue unavailable"})
            return
        if self.path in ('/api/tuning/coder/apply','/api/tuning/coder/benchmark'):
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 1<=length<=4096:raise ValueError("Invalid body")
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict) or set(body)!={"config_id"} or not isinstance(body["config_id"],str) or not re.fullmatch(r"[0-9a-f]{64}",body["config_id"]):raise ValueError("Invalid configuration")
                store=tuning_store()
                profile=store.get("coder",body["config_id"])
                if self.path.endswith('/benchmark'):
                    code,result=service_control.benchmark_owner(self.headers.get('X-SWRLZ-Control-Token',''),profile["settings"])
                    if code==200 and result.get("ok") is True:
                        run=result["benchmark"]
                        if run["config_id"]!=profile["id"]:raise ValueError("Benchmark identity mismatch")
                        store.record(profile["id"],run["suite"],run["environment"],run["metrics"],run["status"])
                    self._control_response(code,result)
                    return
                code,result=service_control.apply_owner(self.headers.get('X-SWRLZ-Control-Token',''),profile["settings"])
                if code==200 and result.get("ok") is True:
                    previous=store.configurations("coder")["selections"].get("last_working")
                    if previous and previous!=profile["id"]:store.select("coder","previous",previous)
                    store.select("coder","last_working",profile["id"])
                    result={**result,"config_id":profile["id"]}
                self._control_response(code,result)
            except (ValueError,TypeError,KeyError):
                self._control_response(400,{"ok":False,"error":"Invalid configuration"})
            except (OSError,sqlite3.Error):
                self._control_response(503,{"ok":False,"error":"Application state uncertain; verify service before retrying"})
            return
        if self.path.endswith('/baseline'):
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 1<=length<=4096:raise ValueError("Invalid body")
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict) or set(body)!={"config_id"} or not isinstance(body["config_id"],str):raise ValueError("Invalid profile")
                model=self.path.split('/')[3]
                store=tuning_store()
                store.select(model,"baseline",body["config_id"])
                self._control_response(200,{"ok":True})
            except (ValueError,TypeError,KeyError):
                self._control_response(400,{"ok":False,"error":"Invalid baseline"})
            except (OSError,sqlite3.Error):
                self._control_response(503,{"ok":False,"error":"Tuning storage unavailable"})
            return
        if self.path.startswith('/api/tuning/'):
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 1<=length<=4096:raise ValueError("Invalid body size")
                body=json.loads(self.rfile.read(length))
                if not isinstance(body,dict) or set(body)!={"settings"}:raise ValueError("Invalid profile")
                model=self.path.rsplit('/',1)[1]
                store=tuning_store()
                ident=store.save(model,body["settings"])
                store.select(model,"staged",ident)
                self._control_response(200,{"ok":True,"config_id":ident,"applied":False})
            except (ValueError,TypeError,KeyError):
                self._control_response(400,{"ok":False,"error":"Invalid tuning profile"})
            except (OSError,sqlite3.Error):
                self._control_response(503,{"ok":False,"error":"Tuning storage unavailable"})
            return
        if self.headers.get('Content-Length')!='2' or self.rfile.read(2)!=b'{}':
            self._control_response(400,{'ok':False,'error':'Expected empty JSON object'});return
        token=self.headers.get('X-SWRLZ-Control-Token','')
        if len(token)>512:
            self._control_response(403,{'ok':False,'error':'Authorization rejected'});return
        code,result=service_control.restart_owner(token)
        self._control_response(code,result)

    def do_GET(self):
        try:
            if self.path in ('/api/tuning/coder','/api/tuning/vision'):
                model=self.path.rsplit('/',1)[1]
                store=tuning_store()
                runtime={}
                if model=="coder":
                    try:
                        code,capability=service_control.exchange("status")
                    except (OSError,ValueError):
                        code,capability=503,{}
                    if code==200 and capability.get("tuning") is True:
                        store.select(model,"factory",store.save(model,{}))
                        values=store.factory_metadata(model,capability.get("factory_values",{}))
                        runtime["factory_values"]=values
                        base=values.get("ram_mib")
                        if base=="Unlimited":
                            base=values.get("observed_ram_mib")
                            runtime["memory_basis"]="observed factory usage; factory limit unlimited"
                        if type(base) is int and base>0:
                            total=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")))//1024
                            target=min(base*3,total-max(2048,total//5))
                            if target>base:
                                store.select(model,"high_memory",store.save(model,{"ram_mib":target}))
                                runtime["memory_target_mib"]=target
                                runtime["memory_requested_mib"]=base*3
                if model=="vision":
                    store.select(model,"factory",store.save(model,{}))
                    receipt=private_json(".resident-tuning-result.json")
                    runtime={"status":receipt.get("status","unknown"),"at":receipt.get("at")}
                    if (MODEL_CACHE/".resident-tuning-pending.json").exists():
                        runtime["status"]="queued"
                    elif receipt.get("status") in ("applied","rolled_back") and isinstance(receipt.get("settings"),dict):
                        if receipt["settings"]==private_json(".resident-tuning.json") and private_json(".resident-ready.json").get("prewarmed") is True:
                            ident=store.save(model,receipt["settings"])
                            store.mark_working(model,ident)
                            runtime["config_id"]=ident
                data=json.dumps({**store.configurations(model),"history":store.history(model),"runtime":runtime},allow_nan=False).encode(); mime='application/json'
            elif self.path=='/api/control/status': data=json.dumps(service_control.status(),allow_nan=False).encode(); mime='application/json'
            elif self.path=='/api/metrics': data=json.dumps(sample(),allow_nan=False).encode(); mime='application/json'
            elif self.path=='/api/deployments': data=json.dumps(actions_snapshot(),allow_nan=False).encode(); mime='application/json'
            elif self.path in ('/api/history?seconds=300','/api/history?seconds=86400','/api/history?seconds=604800'):
                data=json.dumps(history(int(self.path.split('=')[1])),allow_nan=False).encode(); mime='application/json'
            elif self.path in ASSETS:
                name,mime=ASSETS[self.path]; data=(ROOT/name).read_bytes()
            else: self.send_error(404); return
        except Exception:
            self.send_error(503); return
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)
    def log_message(self,*args): pass
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--check':
        d=sample(); assert d['memory']['total']>0 and d['disk']['total']>0; print('TELEMETRY_CHECK_OK')
    else:
        threading.Thread(target=collect_forever,daemon=True).start()
        threading.Thread(target=actions_forever,daemon=True).start()
        ThreadingHTTPServer(('127.0.0.1',8768),Handler).serve_forever()

