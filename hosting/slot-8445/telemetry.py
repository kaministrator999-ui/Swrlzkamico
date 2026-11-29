#!/usr/bin/env python3
"""Fixed, read-only Linux telemetry API and allowlisted static assets."""
import json, os, platform, shutil, ssl, sys, threading, time, urllib.request, urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
def fields(path):
    return Path(path).read_text().splitlines()
def cpu_times():
    v=list(map(int,fields('/proc/stat')[0].split()[1:9]))
    return sum(v),v[3]+v[4]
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
