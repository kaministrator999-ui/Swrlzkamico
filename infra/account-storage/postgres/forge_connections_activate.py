#!/usr/bin/env python3
"""Stage the exact Connected Agents v2 update; activate only after acceptance.

Uses the existing service restart authority. No new sudo rule, credential
access, login override, or database administration is installed here.
"""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from forge_account_activate import atomic, restart, check_ready, get, verify, LIVE, PYTHON, CHAT
from forge_account_stage import syntax
from station_account_adapter import DSN

STATION = "30ae2aa4f477c7842a9b6f9ee453904adf2c1dbc6c5eddbedfe25e60e1c8df3a"
OLD = {
    "forge_agent_runtime.py": "5fbd1311a79d6985b6c506105cc5079949a1af31",
    "forge_agent.html": "eab116d94e41977c2220b723007f6b8ba0cbc2af",
}
CANDIDATE = {
    "forge_agent_runtime.py": "8f3653b45121c9e894d7139eba315f66c899d3cb",
    "forge_agent.html": "fff5b151ef4686beb1fbaa69a4a7449a253abdb7",
    "forge_connection_policy.py": "cce02e5247b98691458e391a7b1b720c09d429f8",
    "forge_connection_invites.py": "bb103d5ea89d1839c9ee9fb61c7e8bbf5fdd48c5",
    "forge_connection_store.py": "9009c72559bcba6918754d0c92d07633ba9f2655",
    "forge_connection_runtime.py": "e67d59cf92f4ebf1294546f7dbf57d5e9565eace",
    "forge_connections.html": "dfcc9c04ddbfb3772e83e4c3185f3c1af6a1660e",
    "forge_qa_view.html": "096a222129d3aac6eded0c72c5fb5cad56de41dc",
}
MIGRATION = "23958e4ee3515059f6bf442d69c021e813dfd290"
ANCHOR = "_ovh_agent.install(app, _legacy_account_session, account_chat_store.load_login)"
REPLACEMENT = (
    "import forge_connection_runtime as _ovh_connections\n"
    "import station_account_adapter as _ovh_connection_station\n"
    "_ovh_connections.install_station(app, station_store=_ovh_connection_station._runtime, "
    "legacy_authenticate=_legacy_account_session, load_login=account_chat_store.load_login)"
)
# A future reviewed release commit must bind the actual CI, browser and
# migration acceptance receipts to this exact candidate. No receipt is
# fabricated or inferred from syntax/HTTP tests.
APPROVAL = None

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()

def regular(path):
    require(path.is_file() and not path.is_symlink(), "Missing or unsafe input: " + path.name)
    return path.read_bytes()

def patch_station(raw):
    text = raw.decode("utf-8")
    require(text.count(ANCHOR) == 1, "Unexpected station registration")
    require("forge_connection_runtime" not in text, "Station already modified")
    # Existing ordinary account guard must remain intact.
    require("AGENT_GRANT_IS_PROJECT_ONLY" in text, "Existing scoped agent guard missing")
    out = text.replace(ANCHOR, REPLACEMENT, 1).encode()
    compile(out, "station.py", "exec")
    return out

def prepare(live=LIVE, source=HERE):
    station = live / "station.py"
    raw = regular(station)
    require(hashlib.sha256(raw).hexdigest() == STATION, "Live station baseline changed")
    require(blob(regular(source / "004_agent_grants.sql")) == MIGRATION, "Migration source drift")
    originals = {station: (raw, stat.S_IMODE(station.stat().st_mode))}
    updates = {station: patch_station(raw)}
    for name, expected in CANDIDATE.items():
        path = live / name
        data = regular(source / name)
        require(blob(data) == expected, "Candidate drift: " + name)
        if name in OLD:
            previous = regular(path)
            require(blob(previous) == OLD[name], "Live component drift: " + name)
            originals[path] = (previous, stat.S_IMODE(path.stat().st_mode))
        else:
            require(not path.exists() and not path.is_symlink(), "Unexpected existing component: " + name)
        if path.suffix == ".py":
            compile(data, name, "exec")
        updates[path] = data
    return originals, updates

def migration_ready():
    # Read-only check; the existing database administrator must apply the
    # reviewed additive migration through the normal authorized procedure.
    query = """SELECT relrowsecurity AND relforcerowsecurity AND
        EXISTS (SELECT 1 FROM pg_constraint
        WHERE conrelid=pg_class.oid AND conname='record_collection_check'
        AND convalidated AND position('agent_grant' in pg_get_constraintdef(oid))>0)
        FROM pg_class WHERE oid=to_regclass('swrlz_account.record')"""
    result = subprocess.check_output(
        ["/usr/bin/psql", "-X", DSN, "-At", "-v", "ON_ERROR_STOP=1", "-c", query],
        text=True, timeout=15).strip()
    require(result == "t", "Migration 004 or existing owner isolation not verified")

def verify_live(updates):
    verify({})
    require(get("/api/forge/projects")[0] == 401, "Existing project guard failed")
    for path in ("/api/forge/agent/grants", "/api/forge/connections/grants"):
        require(get(path)[0] == 401, "Owner route not guarded: " + path)
    require(get("/api/forge/qa/profile")[0] in (401, 403), "QA guest guard failed")
    for route, name in (("/forge/agent", "forge_agent.html"),
                        ("/forge/connections", "forge_connections.html"),
                        ("/forge/qa", "forge_qa_view.html")):
        status, data, _ = get(route)
        require(status == 200 and data == updates[LIVE / name], "Unexpected page: " + route)

def activate():
    require(APPROVAL is not None, "Connected Agents v2 release acceptance absent")
    require(os.geteuid() != 0, "Must use existing unprivileged deployment role")
    originals, updates = prepare()
    syntax(updates)
    migration_ready()
    verify({})
    backup = Path(tempfile.mkdtemp(prefix="forge-connections-backup-", dir=LIVE.parent))
    os.chmod(backup, 0o700)
    for path, (raw, mode) in originals.items():
        atomic(backup / path.name, raw, 0o600)
    changed = []
    restarted = False
    try:
        for path, data in updates.items():
            atomic(path, data, originals[path][1] if path in originals else 0o644)
            changed.append(path)
        subprocess.run([PYTHON, "-c", "from ovh_chat import app"], cwd=LIVE,
                       check=True, timeout=60)
        restarted = True
        restart()
        verify_live(updates)
    except BaseException:
        for path in reversed(changed):
            if path in originals:
                atomic(path, *originals[path])
            else:
                path.unlink(missing_ok=True)
        if restarted:
            restart()
            check_ready()
        print("SWRLZ_CONNECTIONS_V2_ROLLBACK", flush=True)
        raise
    print("SWRLZ_CONNECTIONS_V2_LIVE_GUEST_GUARDS_OK", flush=True)

def main():
    require(os.geteuid() != 0, "Must use existing unprivileged deployment role")
    if sys.argv[1:] == ["--stage"]:
        _, updates = prepare()
        syntax(updates)
        print("SWRLZ_CONNECTIONS_V2_STAGE_OK", flush=True)
    elif sys.argv[1:] == ["--activate"]:
        activate()
    else:
        raise RuntimeError("Specify --stage or --activate")

if __name__ == "__main__":
    main()
