"""Render reviewed Nginx canary fragments. NEVER reads/writes live Nginx config.

Production admin must manually integrate the marked `if` into the two exact named
existing root locations only, preserve legacy blocks verbatim, validate staged diff.
Fixture uses same fragments in an isolated full Nginx config.
"""
from urllib.parse import urlsplit
from pathlib import Path
import re

def safe_path(s):
 s=str(s);assert re.fullmatch(r'/[A-Za-z0-9_./-]+',s) and '..' not in s.split('/');return s

def maps(socket_dir):
 d=safe_path(socket_dir)
 return f'''# Cookie is only an untrusted routing selector, never an authentication decision.
map $http_cookie $swrlz_canary_selected {{
    default 0;
    "~(?:^|;[ ]*)__Host-swrlz-sso-mode=1(?:;|$)" 1;
    "~(?:^|;[ ]*)__Host-swrlz-sso-embed-mode=1(?:;|$)" 1;
}}
map $http_upgrade $swrlz_canary_connection {{ default upgrade; '' close; }}
upstream swrlz_canary_engine {{ server unix:{d}/engine.sock; }}
upstream swrlz_canary_chat {{ server unix:{d}/chat.sock; }}
upstream swrlz_canary_login {{ server unix:{d}/login.sock; }}
'''

def proxy(route,origin,verified=False):
 u=urlsplit(origin);assert u.scheme=='https' and re.fullmatch(r'[A-Za-z0-9.:-]+',u.netloc)
 return f'''proxy_pass http://swrlz_canary_{route};
proxy_http_version 1.1;
proxy_set_header Host {u.netloc};
proxy_set_header X-Swrlz-Ingress-Proto https;
proxy_set_header X-Swrlz-Ingress-Route {route};
proxy_set_header X-Swrlz-Ingress-Verified-User {'$remote_user' if verified else '""'};
proxy_set_header X-Forwarded-For "";
proxy_set_header X-Forwarded-Host "";
proxy_set_header X-Forwarded-Proto "";
proxy_set_header Authorization {'""' if route=='login' else '$http_authorization'};
proxy_set_header Upgrade $http_upgrade;
proxy_set_header Connection $swrlz_canary_connection;
proxy_request_buffering off;
proxy_buffering off;
proxy_read_timeout 3600s;
proxy_send_timeout 3600s;
proxy_intercept_errors off;
access_log off;
error_log /dev/null crit;
'''

def app_server_additions(route,origin):
 assert route in ('engine','chat')
 return f'''# Add inside this exact existing named server; do not modify raw-IP vhosts.
error_page 418 = @swrlz_{route}_canary;
location ^~ /_sso/ {{
    # This new reserved namespace is protected by the gateway, not original static/proxy.
    auth_basic off;
    {proxy(route,origin)}
}}
location @swrlz_{route}_canary {{
    # Only reached by explicit marker; gateway checks actual durable auth, fails closed.
    auth_basic off;
    {proxy(route,origin)}
}}
# Add this single return inside EXISTING location / (preserve all prior auth/root/proxy):
# if ($swrlz_canary_selected) {{ return 418; }}
'''

def login_server(origin,listen,cert,key,htpasswd):
 u=urlsplit(origin);assert u.scheme=='https' and re.fullmatch(r'[A-Za-z0-9.-]+',u.hostname);assert re.fullmatch(r'[A-Za-z0-9. :]+',listen)
 return f'''server {{
 listen {listen} ssl;
 server_name {u.hostname};
 ssl_certificate {safe_path(cert)};
 ssl_certificate_key {safe_path(key)};
 ssl_protocols TLSv1.2 TLSv1.3;
 add_header Strict-Transport-Security "max-age=31536000" always;
 location = /_sso/verify {{
  # Existing same owner credential source, native Nginx verification. No plaintext/hash to Python.
  auth_basic "Swyrlz opt-in server sign in";
  auth_basic_user_file {safe_path(htpasswd)};
  {proxy('login',origin,True)}
 }}
 location ^~ /_sso/ {{ auth_basic off; {proxy('login',origin)} }}
 location / {{ return 404; }}
}}
'''

def fixture_config(directory,origins,cert,key,htpasswd,docroot,upstream,enabled):
 d=safe_path(directory);cert=safe_path(cert);key=safe_path(key);ht=safe_path(htpasswd);root=safe_path(docroot)
 e,c,l=origins;assert re.fullmatch(r'http://127\.0\.0\.1:[0-9]+',upstream)
 def server(route,origin,content):
  u=urlsplit(origin);a=app_server_additions(route,origin) if enabled else '';i='if ($swrlz_canary_selected) { return 418; }' if enabled else ''
  return f'''server {{ listen {u.hostname}:{u.port} ssl; server_name {u.hostname}; ssl_certificate {cert};ssl_certificate_key {key}; auth_basic "Legacy protected fixture";auth_basic_user_file {ht};
  {a}
  location / {{ {i} {content} }}
 }}'''
 # Raw-IP fixture represents untouched alternate vhosts. Use cert SAN fourth loopback.
 raw=f'''server {{listen 127.0.0.4:18446 ssl;server_name 127.0.0.4;ssl_certificate {cert};ssl_certificate_key {key};auth_basic "Legacy raw fixture";auth_basic_user_file {ht};location / {{root {root};index index.html;}}}}'''
 return f'''daemon off; pid {d}/nginx.pid; error_log {d}/nginx-error.log crit; events {{worker_connections 256;}} http {{ include /etc/nginx/mime.types; access_log off; {maps(d+'/sockets') if enabled else ''}
 {server('engine',e,f'root {root};index index.html;try_files $uri $uri/ =404;')}
 {server('chat',c,f'proxy_pass {upstream};proxy_set_header Host {urlsplit(c).netloc};proxy_set_header Authorization "";')}
 {login_server(l,urlsplit(l).hostname+':'+str(urlsplit(l).port),cert,key,ht) if enabled else ''}
 {raw}
 }}'''
