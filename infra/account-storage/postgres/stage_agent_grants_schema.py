#!/usr/bin/env python3
"""Apply only the reviewed additive grant-collection constraint.

Runs via the existing restricted database staging lane. No account routes,
credentials, application files, service configuration or permissions change.
"""
import hashlib
import os
from pathlib import Path
import re
import subprocess

SOURCE = Path(__file__).resolve().parent
DSN = "host=/var/run/postgresql port=55432 dbname=swrlz_accounts user=swrlz_account_app"
CMD = ["/usr/bin/psql", "-X", DSN, "-v", "ON_ERROR_STOP=1", "-At"]
OLD = {"chat_thread","chat_message","chat_job","chat_event","chat_memory",
       "profile","lore","rapport","proposal","engine_project","engine_asset","engine_workspace"}
NEW = OLD | {"agent_grant"}

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def query(sql):
    return subprocess.check_output(CMD + ["-c", sql], text=True, timeout=15).strip()

def check():
    require(query("SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid=to_regclass('swrlz_account.record')") == "t",
            "Existing record isolation not verified")
    definition = query("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='swrlz_account.record'::regclass AND conname='record_collection_check' AND convalidated AND contype='c'")
    values = set(re.findall(r"'([a-z_]+)'", definition))
    shape = re.sub(r"'[a-z_]+'::text", "VALUE", definition)
    require(re.fullmatch(r"CHECK \(\(collection = ANY \(ARRAY\[VALUE(?:, VALUE)*\]\)\)\)", shape) is not None,
            "Unexpected live collection constraint shape")
    require(values in (OLD, NEW), "Unexpected live collection allowlist")
    return values

def main():
    require(os.geteuid() != 0, "Restricted deployment role required")
    require(query("SELECT current_user,current_database(),current_setting('server_version_num')::int/10000,current_setting('listen_addresses'),NOT rolsuper AND NOT rolbypassrls FROM pg_roles WHERE rolname=current_user") == "swrlz_account_app|swrlz_accounts|15||t", "Existing database authority not verified")
    path = SOURCE / "004_agent_grants.sql"
    require(path.is_file() and not path.is_symlink(), "Missing reviewed migration")
    raw = path.read_bytes()
    require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest() == "23958e4ee3515059f6bf442d69c021e813dfd290", "Reviewed migration drift")
    if check() == OLD:
        subprocess.run(CMD + ["-c", "SET lock_timeout='5s'; SET statement_timeout='25s'", "-f", str(path)],
                       check=True, timeout=40)
    require(check() == NEW, "New collection constraint not verified")
    print("SWRLZ_AGENT_GRANTS_SCHEMA_STAGE_OK", flush=True)

if __name__ == "__main__":
    main()
