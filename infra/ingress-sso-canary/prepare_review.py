"""Administrator-only OFFLINE review bundle generator; never writes /etc or reloads Nginx.

Requires explicit approved paths supplied by the administrator. No htpasswd/key
contents opened by this tool. Generated shared trust token is not printed.
"""
import argparse,json,os,re,ssl,stat,subprocess
from pathlib import Path
from protocol_core import token
from nginx_canary import maps,app_server_additions,login_server,safe_path
from canary_gateway import ENGINE,CHAT,LOGIN_ORIGIN
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--owner-username',required=True);p.add_argument('--engine-htpasswd',required=True);p.add_argument('--chat-htpasswd',required=True);p.add_argument('--login-cert',required=True);p.add_argument('--login-key',required=True);p.add_argument('--engine-body-limit',required=True);p.add_argument('--chat-body-limit',required=True);p.add_argument('--chat-read-timeout-seconds',required=True,type=int);a=p.parse_args()
if os.geteuid()!=0:raise SystemExit('STOP: administrator only')
output=Path(a.output);assert output.is_absolute() and output.parent==Path('/var/tmp') and re.fullmatch(r'swrlz-sso-review-[A-Za-z0-9_-]+',output.name),'choose a fresh /var/tmp/swrlz-sso-review-NAME path'
assert re.fullmatch(r'[A-Za-z0-9_.@-]{1,128}',a.owner_username)
paths=[Path(safe_path(x)) for x in (a.engine_htpasswd,a.chat_htpasswd,a.login_cert,a.login_key)];h1,h2,cert,key=paths
for path in paths:
 s=path.stat();assert stat.S_ISREG(s.st_mode) and not s.st_mode&0o022,'credential/certificate path must be regular and not group/world-writable'
a1,a2=h1.stat(),h2.stat();assert (a1.st_dev,a1.st_ino)==(a2.st_dev,a2.st_ino),'existing Engine/Chat Basic identity files differ; no shared entitlement assumed'
assert key.stat().st_uid==0 and not key.stat().st_mode&0o007,'private TLS key must be root-owned and not world-accessible'
# Read only public cert metadata, no private key contents or htpasswd contents.
assert subprocess.run(['openssl','x509','-in',str(cert),'-noout','-checkhost','swrlz-login.duckdns.org'],capture_output=True,timeout=10).returncode==0,'dedicated login cert hostname mismatch'
assert subprocess.run(['openssl','x509','-in',str(cert),'-noout','-checkend','604800'],capture_output=True,timeout=10).returncode==0,'dedicated login cert expires within seven days'
assert 30<=a.chat_read_timeout_seconds<=86400;assert all(re.fullmatch(r'[0-9]+[kKmMgG]?',x) for x in (a.engine_body_limit,a.chat_body_limit))
os.umask(0o077);output.mkdir(mode=0o700,exist_ok=False);trust=token()
config={'mode':'opt-in-canary','owner_username':a.owner_username,'nginx_trust':trust,'upstream_read_timeout':a.chat_read_timeout_seconds,'login_origin':LOGIN_ORIGIN,'apps':{'engine':{'origin':ENGINE},'chat':{'origin':CHAT,'upstream':'http://127.0.0.1:8766'}},'engine_docroot':'/var/www/swrlz-engine','state_dir':'/var/lib/swrlz-sso-canary','socket_dir':'/run/swrlz-sso-canary','ttl':{'root':28800,'app':28800,'attempt':180,'code':30,'login':120,'mode':2592000}}
files={'config.json':json.dumps(config,indent=2)+'\n','swrlz-sso-canary-trust.conf':'map $host $swrlz_canary_trust { default "'+trust+'"; }\n','http-fragment.conf':maps('/run/swrlz-sso-canary'),'engine-server-additions.conf':app_server_additions('engine',ENGINE,a.engine_body_limit,a.chat_read_timeout_seconds),'chat-server-additions.conf':app_server_additions('chat',CHAT,a.chat_body_limit,a.chat_read_timeout_seconds),'login-vhost.conf':login_server(LOGIN_ORIGIN,'443',cert,key,h1)}
for name,data in files.items():
 fd=os.open(output/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:f.write(data)
print('OFFLINE_REVIEW_BUNDLE_READY: exact same Basic identity file inode, dedicated cert hostname/expiry checked, owner-only output created; no live config changed. Do not share config or trust include.')
