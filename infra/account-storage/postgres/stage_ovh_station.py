#!/usr/bin/env python3
"""Stage compatible database schema and driver; never restart or change live application source."""
import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path("/srv/swrlz/staging/chat-ovh-preview")
SOURCE = Path("/srv/swrlz/source/infra/account-storage/postgres")
PYTHON = "/srv/swrlz/chat-venv/bin/python"
DSN = "host=/var/run/postgresql port=55432 dbname=swrlz_accounts user=swrlz_account_app"
EXPECTED = {
    "station.py":"33858db58f2bbb0485a7b085eb5156cae92fcbca6ef3d13df673b55b51a83408",
    "account_chat_store.py":"a40364a679c9748065dbb8b1528fe3d576447f2e7ae6cc870b036f4acdc21c52",
}
SUPPORTED = {"configured","save_login","load_login","revoke_login","load_chat","save_chat"}
DRIVER = "3.3.9"  # exact version verified in PostgreSQL 15 CI run 46286153805

def run(args, **kwargs):
    return subprocess.run(args, check=True, timeout=90, **kwargs)

def verify_contract():
    for name,expected in EXPECTED.items():
        p=ROOT/name
        assert p.is_file() and p.resolve().is_relative_to(ROOT.resolve())
        assert hashlib.sha256(p.read_bytes()).hexdigest()==expected, "Live source drift: "+name
    found=set()
    for p in sorted(ROOT.glob("*.py")):
        if not p.is_file() or not p.resolve().is_relative_to(ROOT.resolve()) or p.stat().st_size>4*1024*1024:
            raise RuntimeError("Unexpected top-level source: "+p.name)
        tree=ast.parse(p.read_bytes())
        aliases=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):
                aliases.update(a.asname or a.name for a in n.names if a.name=="account_chat_store")
            elif isinstance(n,ast.ImportFrom) and n.module=="account_chat_store":
                found.update((p.name,a.name) for a in n.names)
        for n in ast.walk(tree):
            if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id in aliases:
                found.add((p.name,n.attr))
    for name,method in sorted(found):
        print("ACCOUNT_STORE_CALLER",name,method,flush=True,file=sys.stderr)
    unexpected={method for _,method in found}-SUPPORTED
    if unexpected:
        raise RuntimeError("Additional account interface requires review: "+",".join(sorted(unexpected)))
    if not SUPPORTED.issubset({method for _,method in found}):
        raise RuntimeError("Expected account API calls not found")
    print("SWRLZ_ACCOUNT_COMPAT_CALLERS_OK",flush=True)

def database_preflight():
    cmd=["/usr/bin/psql","-X",DSN,"-v","ON_ERROR_STOP=1","-At"]
    result=subprocess.check_output(cmd+["-c",
        "SELECT current_user, current_database(), current_setting('server_version_num')::int/10000, current_setting('listen_addresses'), NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user"],
        text=True,timeout=15).strip()
    assert result=="swrlz_account_app|swrlz_accounts|15||t","Unexpected database identity or access"
    print("SWRLZ_POSTGRES15_PEER_SOCKET_OK",flush=True)
    return cmd

def install_driver():
    check=[PYTHON,"-I","-c","import psycopg; assert psycopg.__version__=='"+DRIVER+"'; print('SWRLZ_POSTGRES_DRIVER_OK',psycopg.__version__)"]
    if subprocess.run(check,capture_output=True,timeout=15).returncode!=0:
        # Add only these two wheels, no other dependency upgrades.
        run([PYTHON,"-I","-m","pip","--disable-pip-version-check","--require-virtualenv",
             "install","--index-url","https://pypi.org/simple","--only-binary=:all:",
             "--no-deps","psycopg=="+DRIVER,"psycopg-binary=="+DRIVER])
    run(check)

def main():
    assert os.geteuid()!=0 and Path(PYTHON).is_file()
    verify_contract()
    cmd=database_preflight()
    install_driver()
    # This is additive, idempotent, and changes only the new PostgreSQL database.
    run(cmd+["-f",str(SOURCE/"002_station_compat.sql")])
    result=subprocess.check_output(cmd+["-c",
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='swrlz_account' AND table_name='login_session' AND column_name IN ('user_key_id','user_ciphertext')"],text=True,timeout=15).strip()
    assert result=="2"
    print("SWRLZ_ACCOUNT_STAGE_OK",flush=True)

if __name__=="__main__":
    main()
