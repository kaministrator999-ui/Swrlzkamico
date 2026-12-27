"""Print only reviewed canary fragments, NEVER edit actual Nginx files."""
import argparse
from nginx_canary import maps,app_server_additions,login_server
from canary_gateway import ENGINE,CHAT,LOGIN_ORIGIN
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--login-cert',required=True);p.add_argument('--login-key',required=True);p.add_argument('--same-owner-htpasswd-path',required=True);a=p.parse_args()
print('# New http{} include:\n'+maps('/run/swrlz-sso-canary'))
print('# ENGINE named server only:\n'+app_server_additions('engine',ENGINE))
print('# CHAT named server only:\n'+app_server_additions('chat',CHAT))
print('# Separate verified-DNS login named server:\n'+login_server(LOGIN_ORIGIN,'443',a.login_cert,a.login_key,a.same_owner_htpasswd_path))
