#!/usr/bin/env python3
"""Add the tested OAuth schema and verify actual source patch without activation."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
SOURCE=Path(__file__).resolve().parent
DSN="host=/var/run/postgresql port=55432 dbname=swrlz_accounts user=swrlz_account_app"
def main():
    assert os.geteuid()!=0
    spec=importlib.util.spec_from_file_location("github_patch",SOURCE/"patch_github_oauth.py")
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    live=ROOT/"github_connection.py"
    assert live.is_file() and not live.is_symlink()
    candidate=p.patch_source(live.read_text())
    compile(candidate,str(live),"exec")
    for name in ("github_oauth_store.py","github_oauth_runtime.py"):
        assert not (ROOT/name).exists() and not (ROOT/name).is_symlink()
        compile((SOURCE/name).read_bytes(),name,"exec")
    print("SWRLZ_GITHUB_OAUTH_REAL_PATCH_OK",flush=True)
    cmd=["/usr/bin/psql","-X",DSN,"-v","ON_ERROR_STOP=1","-At"]
    row=subprocess.check_output(cmd+["-c","SELECT current_user,current_database(),current_setting('server_version_num')::int/10000,current_setting('listen_addresses'),NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user"],text=True,timeout=15).strip()
    assert row=="swrlz_account_app|swrlz_accounts|15||t"
    subprocess.run(cmd+["-f",str(SOURCE/"003_github_oauth.sql")],check=True,timeout=30)
    row=subprocess.check_output(cmd+["-c","SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid=to_regclass('swrlz_account.github_oauth')"],text=True,timeout=15).strip()
    assert row=="t"
    print("SWRLZ_GITHUB_OAUTH_STAGE_OK",flush=True)
if __name__=="__main__":main()
