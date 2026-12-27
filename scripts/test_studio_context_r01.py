#!/usr/bin/env python3
"""Bounded review-source guards; isolated browser drives actual user entry points."""
import json,sys
from pathlib import Path
from patch_studio_context_r01 import patch_runtime,patch_html
base,out=map(Path,sys.argv[1:3]);manifest=json.loads((out/'manifest.json').read_text());cand=out/'overlay'
assert manifest['qaOnly'] is True and manifest['deploymentApproved'] is False
assert len(manifest['assets'])==8
changed={p for p in manifest['assets'] if (base/p).read_bytes()!=(cand/p).read_bytes()}
assert changed=={'index.html','modeler.html','swrlz-engine-v11.552.js'}
s=(cand/'swrlz-engine-v11.552.js').read_text();assert patch_runtime((base/'swrlz-engine-v11.552.js').read_text())==s
for name in ['index.html','modeler.html']:assert (cand/name).read_text()==patch_html((base/name).read_text())
assert 'q(\'ef628LaunchMenu\').onclick=open;q(\'ef628HubMenu\').onclick=open' not in s
lo=s.index('// SE-CONTEXT-R01');hi=s.index('q(\'ef628SinglePlayer\').onclick=',lo);route=s[lo:hi]
assert "p?.kind===ef194.kind&&p?.arpg?.schema==='emberfall-arpg-v1'&&p.arpg.zone==='Lanternreach'" in route
assert "record.role==='menu'" in route and 'seLevelsOwns()' in route and 'menuButton.disabled=!route.kind' in route
assert 'currentProject.name' not in route and 'menuButton.onclick=openActiveProjectMenu' in route
assert 'q(\'ef628HubMenu\').onclick=open' in route
a=s[s.index('function onAccount(){if(finished)return;'):s.index('function install2(){if(started)return;')]
assert 'accountAPI()?.status?.()' in a and 'event.detail' not in a
a=s[s.index('if(type==="account.status"){'):s.index('if(type==="account.signInRequested"){')]
assert a.count('swrlz:account-assets')==1 and a.index('se176AccountState(payload)')<a.index('window.dispatchEvent')
assert 'token=' not in a and 'credential' not in a
assert 'login.hidden=account==="connected";login.disabled=account==="connected"||account==="pending"' in s
assert 'Account check timed out. Retry or continue with on-device projects' in s
assert 'Drive authorization is separate.' in s and 'cloudReady:se176CloudListPhase==="ready"' in s
# Existing account transport, secure popup, native project load and XR are not replaced.
for marker in ['CHAT_ORIGIN="https://swrlz-chat.duckdns.org:8443"','function handshake(event)','rpc("account.signIn")','function efLanternreachOpenProject','function efLanternreachReferenceSet','function seLevelsCapture()']:
 assert marker in s
print('PASS_STUDIO_CONTEXT_R01_SOURCE_GUARDS')
