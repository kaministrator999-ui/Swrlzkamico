"""Explicit approved rollback utility: revoke only this canary's stored sessions.
Run as dedicated service user AFTER stopping the canary service; no app config,
Nginx, production credentials, Engine assets, Chat records or inference touched.
"""
import os
from pathlib import Path
from protocol_core import Store
STATE=Path('/var/lib/swrlz-sso-canary');RUN=Path('/run/swrlz-sso-canary')
if __name__=='__main__':
 if os.geteuid()==0:raise SystemExit('Run as dedicated canary service user, not root')
 if any((RUN/(x+'.sock')).exists() for x in ('engine','chat','login')):raise SystemExit('Stop canary service first; no concurrent session writes')
 if not (STATE/'sessions.db').is_file():raise SystemExit('No canary database to revoke')
 s=Store(str(STATE/'sessions.db'));s.db.execute('BEGIN IMMEDIATE')
 try:
  s.run('UPDATE roots SET revoked=1')
  for name in ('attempts','challenges','codes','embed_grants','bootstrap'):s.run('DELETE FROM '+name)
  s.db.commit()
 except Exception:s.db.rollback();raise
 finally:s.db.close()
 print('CANARY_SESSION_REVOCATION_COMPLETE: only opt-in ingress sessions invalidated')
