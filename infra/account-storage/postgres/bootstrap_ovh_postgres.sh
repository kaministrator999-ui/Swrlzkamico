#!/bin/bash
# One-time administrator bootstrap; does NOT change the live Chat service.
# Run only on the existing Debian OVH host with the reviewed schema file.
# PostgreSQL is dedicated to this application and has no TCP listener.
set -Eeuo pipefail
umask 077
test "$(id -u)" = 0
test "$#" = 1
SCHEMA=$1
test -f "$SCHEMA" && test ! -L "$SCHEMA"
UNIT=swrlz-chat-preview.service
APP_USER=$(systemctl show "$UNIT" -p User --value)
[[ "$APP_USER" =~ ^[a-z_][a-z0-9_-]*$ ]] && test "$APP_USER" != root
test "$(id -u "$APP_USER")" -ne 0
test "$(systemctl show "$UNIT" -p ActiveState --value)" = active
CLUSTER=swrlzaccounts
PORT=55432
DB=swrlz_accounts
ROLE=swrlz_account_app
SOCKET=/var/run/postgresql
KEYDIR=/etc/swrlz-account-storage
# Reject pre-existing cluster/key state rather than reinitialize any data.
test ! -e "$KEYDIR" || { echo "Existing account key directory: stop and inspect"; exit 1; }
if command -v pg_lsclusters >/dev/null; then
    if pg_lsclusters --no-header | awk -v c="$CLUSTER" -v p="$PORT" '$2==c || $3==p {found=1} END {exit !found}'; then
        echo "Existing account cluster or port: stop and inspect"; exit 1
    fi
fi
if ss -H -ltn "sport = :$PORT" | grep -q .; then
    echo "Account database port already in use"; exit 1
fi
# Do not install any remote repository or third-party database package.
# Debian may create its normal default PostgreSQL cluster on initial install.
# Do not alter or remove that cluster; the dedicated account cluster is separate.
if ! command -v pg_createcluster >/dev/null || ! ls /usr/lib/postgresql/*/bin/postgres >/dev/null 2>&1; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y postgresql
fi
if pg_lsclusters --no-header | awk -v c="$CLUSTER" -v p="$PORT" '$2==c || $3==p {found=1} END {exit !found}'; then
    echo "Existing account cluster or port: stop and inspect"; exit 1
fi
VERSION=$(find /usr/lib/postgresql -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | grep -E '^[0-9]+$' | sort -n | tail -1)
test -x "/usr/lib/postgresql/$VERSION/bin/postgres"
pg_createcluster --port "$PORT" --start-conf=auto "$VERSION" "$CLUSTER" -- --auth-local=peer --auth-host=scram-sha-256
CONF="/etc/postgresql/$VERSION/$CLUSTER"
test -f "$CONF/postgresql.conf"
cat >> "$CONF/postgresql.conf" <<'CONF'
# Dedicated SWRLZ account database: Unix-domain socket only.
listen_addresses = ''
unix_socket_directories = '/var/run/postgresql'
CONF
cat > "$CONF/pg_hba.conf" <<'HBA'
local all postgres peer
local swrlz_accounts swrlz_account_app peer map=swrlz_account
local all all reject
HBA
printf 'swrlz_account %s %s\n' "$APP_USER" "$ROLE" > "$CONF/pg_ident.conf"
pg_ctlcluster "$VERSION" "$CLUSTER" start
admin() {
    runuser -u postgres -- psql -X -h "$SOCKET" -p "$PORT" -U postgres -v ON_ERROR_STOP=1 "$@"
}
app() {
    runuser -u "$APP_USER" -- psql -X -h "$SOCKET" -p "$PORT" -U "$ROLE" -d "$DB" -v ON_ERROR_STOP=1 "$@"
}
test "$(admin -d postgres -Atc 'SHOW listen_addresses')" = ""
test "$(admin -d postgres -Atc 'SHOW port')" = "$PORT"
admin -d postgres <<'SQL'
CREATE ROLE swrlz_account_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOREPLICATION;
CREATE DATABASE swrlz_accounts OWNER swrlz_account_app;
REVOKE ALL ON DATABASE swrlz_accounts FROM PUBLIC;
SQL
# Feed schema through stdin to the non-superuser application role.
app < "$SCHEMA"
test "$(app -Atc 'SELECT current_user')" = "$ROLE"
test "$(app -Atc "SELECT count(*) FROM swrlz_account.identity")" = 0
test "$(app -Atc "SELECT count(*) FROM pg_roles WHERE rolname=current_user AND NOT rolsuper AND NOT rolbypassrls")" = 1
if ss -H -ltn "sport = :$PORT" | grep -q .; then
    echo "Unexpected TCP listener; stopping dedicated cluster"
    pg_ctlcluster "$VERSION" "$CLUSTER" stop
    exit 1
fi
# Generate the fresh encryption key exactly once, keep it root-only until a
# later reviewed service-credential configuration. Never print it.
install -d -m 0700 -o root -g root "$KEYDIR"
python3 - "$KEYDIR" <<'PY'
import os, secrets, sys
from pathlib import Path
path = Path(sys.argv[1]) / "record-key-v1.hex"
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as f:
    f.write(secrets.token_hex(32) + "\n")
    f.flush()
    os.fsync(f.fileno())
PY
printf 'SWRLZ_POSTGRES_BOOTSTRAP_OK cluster=%s port=%s service_user=%s\n' "$CLUSTER" "$PORT" "$APP_USER"
printf 'SWRLZ_POSTGRES_UNIX_SOCKET_ONLY\n'
printf 'SWRLZ_ACCOUNT_KEY_CREATED_ROOT_ONLY\n'
printf 'Live Chat/Engine configuration and external Upstash data unchanged.\n'
