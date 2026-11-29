#!/usr/bin/env python3
"""Fixed, read-only Linux telemetry API and allowlisted static assets."""
import json, os, platform, shutil, ssl, sys, threading, time, urllib.request, urllib.error, sqlite3, re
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
def processes():
    groups={k:{'name':k,'count':0,'rss':0} for k in ('§C chat','§E engine','AI inference','Chromium','Dashboard')}
    observed=0
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            status=(p/'status').read_text()
            name=next(x.split(':',1)[1].strip() for x in status.splitlines() if x.startswith('Name:')).lower()
            cg=(p/'cgroup').read_text().lower()
            # Match executable names and known service units, not arbitrary command arguments.
            if 'chrom' in name: key='Chromium'
            elif name.startswith('llama') or 'llama' in cg or 'inference' in cg: key='AI inference'
            elif 'swrlz-chat' in cg: key='§C chat'
            elif 'swrlz-engine' in cg: key='§E engine'
            elif 'swrlz-hosting-8445' in cg: key='Dashboard'
            else: continue
            m=re.search(r'^VmRSS:\s+(\d+)\s+kB',status,re.M)
            if not m: continue
            groups[key]['count']+=1; groups[key]['rss']+=int(m[1])*1024
            observed+=1
        except (OSError,StopIteration,ValueError): continue
    return list(groups.values())
def inference_metrics():
    try:
        with urllib.request.urlopen('http://127.0.0.1:16947/metrics',timeout=1) as r:
            body=r.read(131072).decode()
        out={}
        for key,metric in [('tokens_per_second','tokens_per_second'),('active_requests','requests_processing'),('queued_requests','requests_deferred')]:
            m=re.search(r'^llamacpp:'+metric+r'\s+([0-9.eE+-]+)\s*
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
        ct=cpu_times(); nt=net_times()
        cpu=rx=tx=None
        cores={k:None for k in ct if k!="cpu"}
        if LAST:
            then,oldc,oldn=LAST
            cpu=cpu_percent(ct["cpu"],oldc["cpu"])
            cores={k:cpu_percent(v,oldc[k]) if k in oldc else None for k,v in ct.items() if k!="cpu"}
            rx=max(0,nt[0]-oldn[0])/(now-then); tx=max(0,nt[1]-oldn[1])/(now-then)
        LAST=(now,ct,nt)
        m=mem(); disk=shutil.disk_usage('/')
        info=next((r.split(':',1)[1].strip() for r in fields('/proc/cpuinfo') if r.startswith('model name')),platform.machine())
        services=[check('§E protected gateway','https://127.0.0.1/',True),check('§C chat','http://127.0.0.1:8766/'),check('AI inference','http://127.0.0.1:16947/health')]
        d={'timestamp':time.time(),'cpu':cpu,'cores':cores,'workloads':processes(),'inference':inference_metrics(),'memory':usage(m['MemTotal'],m['MemAvailable']),'swap':usage(m['SwapTotal'],m['SwapFree']),'disk':usage(disk.total,disk.free),'uptime':float(fields('/proc/uptime')[0].split()[0]),'load':os.getloadavg(),'network':{'rx':rx,'tx':tx},'spec':{'cpu':info,'cores':os.cpu_count(),'os':platform.freedesktop_os_release().get('PRETTY_NAME','Linux'),'arch':platform.machine()},'services':services}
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
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/dashboard.js':('dashboard.js','text/javascript; charset=utf-8')}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path=='/api/metrics': data=json.dumps(sample(),allow_nan=False).encode(); mime='application/json'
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
        ThreadingHTTPServer(('127.0.0.1',8768),Handler).serve_forever()
,body,re.M)
            if m:
                import math
                v=float(m[1])
                if math.isfinite(v) and v>=0: out[key]=v
        return out
    except (OSError,ValueError): return {}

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
    try:
        opts={'timeout':2}
        if protected: opts['context']=ssl._create_unverified_context() # loopback edge only; not external TLS validation
        with urllib.request.urlopen(url,**opts) as r:
            state='Healthy' if r.status==200 and not protected else 'Unexpected response'
            if name=='AI inference' and json.loads(r.read(4096)).get('status')!='ok': state='Not ready'
    except urllib.error.HTTPError as e:
        state='Healthy' if protected and e.code==401 and 'Basic' in e.headers.get('WWW-Authenticate','') else 'Unavailable'
    except (OSError,ValueError): state='Unavailable'
    return {'name':name,'state':state}
LOCK=threading.Lock()
LAST=None
CACHE=None
def sample():
    global LAST,CACHE
    with LOCK:
        now=time.monotonic()
        if CACHE and now-CACHE[0]<2: return CACHE[1]
        ct=cpu_times(); nt=net_times()
        cpu=rx=tx=None
        if LAST:
            then,oldc,oldn=LAST
            delta=ct[0]-oldc[0]
            if delta>0: cpu=round(100*max(0,min(delta,delta-(ct[1]-oldc[1])))/delta,1)
            rx=max(0,nt[0]-oldn[0])/(now-then); tx=max(0,nt[1]-oldn[1])/(now-then)
        LAST=(now,ct,nt)
        m=mem(); disk=shutil.disk_usage('/')
        info=next((r.split(':',1)[1].strip() for r in fields('/proc/cpuinfo') if r.startswith('model name')),platform.machine())
        services=[check('§E protected gateway','https://127.0.0.1/',True),check('§C chat','http://127.0.0.1:8766/'),check('AI inference','http://127.0.0.1:16947/health')]
        d={'timestamp':time.time(),'cpu':cpu,'memory':usage(m['MemTotal'],m['MemAvailable']),'swap':usage(m['SwapTotal'],m['SwapFree']),'disk':usage(disk.total,disk.free),'uptime':float(fields('/proc/uptime')[0].split()[0]),'load':os.getloadavg(),'network':{'rx':rx,'tx':tx},'spec':{'cpu':info,'cores':os.cpu_count(),'os':platform.freedesktop_os_release().get('PRETTY_NAME','Linux'),'arch':platform.machine()},'services':services}
        CACHE=(now,d)
        return d
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/index.html':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/dashboard.js':('dashboard.js','text/javascript; charset=utf-8')}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path=='/api/metrics': data=json.dumps(sample(),allow_nan=False).encode(); mime='application/json'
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
        ThreadingHTTPServer(('127.0.0.1',8768),Handler).serve_forever()
