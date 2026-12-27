"""Generate local synthetic staging config. Never use the real server credential."""
import argparse, getpass, hashlib, json, os, secrets, subprocess
from pathlib import Path
from gateway import token
p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('--engine-upstream-port',type=int,required=True);p.add_argument('--chat-upstream-port',type=int,required=True);p.add_argument('--experimental-embed',action='store_true');p.add_argument('--loopback-tcp-backchannel',action='store_true');args=p.parse_args()
path=Path(args.directory).resolve();path.mkdir(mode=0o700);assert path.stat().st_mode&0o077==0
if args.engine_upstream_port==args.chat_upstream_port or any(n in {18443,18444,18445,18448} or not 1024<=n<=65535 for n in [args.engine_upstream_port,args.chat_upstream_port]):raise SystemExit('Choose two distinct non-reserved local staging ports')
pw=getpass.getpass('Synthetic staging-only password (NOT your production password): ')
if len(pw)<16 or len(pw)>512:raise SystemExit('Use at least 16 characters for synthetic stage credential')
if pw!=getpass.getpass('Confirm synthetic staging-only password: '):raise SystemExit('Passwords differ')
salt=secrets.token_bytes(24);rounds=600000;cert=path/'tls.crt';key=path/'tls.key';subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','7','-subj','/CN=login.test','-addext','subjectAltName=DNS:engine.test,DNS:chat.test,DNS:login.test,IP:127.0.0.1,IP:127.0.0.2,IP:127.0.0.3','-keyout',str(key),'-out',str(cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
cfg={'staging_only':True,'username':'stage-owner','password_salt':salt.hex(),'password_hash':hashlib.pbkdf2_hmac('sha256',pw.encode(),salt,rounds).hex(),'password_rounds':rounds,'cert':str(cert),'key':str(key),'database':str(path/'sessions.db'),'login_origin':'https://127.0.0.3:18445','apps':{'engine':{'origin':'https://127.0.0.1:18443','upstream':'http://127.0.0.1:'+str(args.engine_upstream_port),'exchange_secret':token()},'chat':{'origin':'https://127.0.0.2:18444','upstream':'http://127.0.0.1:'+str(args.chat_upstream_port),'exchange_secret':token()}}}
if args.experimental_embed:cfg['experimental_partitioned_embed']={'engine':'chat'}
if args.loopback_tcp_backchannel:cfg['private_tcp_port']=18448
else:cfg['private_socket']=str(path/'exchange.sock')
f=path/'stage.json';fd=os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as out:json.dump(cfg,out,indent=2)
print('Generated isolated staging config:',f)
