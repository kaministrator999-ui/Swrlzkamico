#!/bin/bash
# Administrator-only activation. Existing forced command, key and sudo policy unchanged.
set -Eeuo pipefail
test "$(id -u)" = 0
test "$#" = 1
SRC=$1
GATE=/usr/local/bin/swrlz-deploy-gate
BACKUP=/usr/local/bin/swrlz-deploy-gate.pre-revision
LOCKDIR=/var/lib/swrlz-revision-gate
test -f "$SRC" && test ! -L "$SRC"
test -f "$GATE" && test ! -L "$GATE"
test "$(stat -c %u "$GATE")" = 0
mode=$(stat -c %a "$GATE")
(( (8#$mode & 022) == 0 ))
test ! -e "$BACKUP" && test ! -L "$BACKUP"
id swrlz-deploy >/dev/null
group=$(id -gn swrlz-deploy)
test ! -e "$LOCKDIR" && test ! -L "$LOCKDIR"
install -d -o root -g "$group" -m 0750 "$LOCKDIR"
install -o root -g "$group" -m 0660 /dev/null "$LOCKDIR/checkout.lock"
install -o root -g root -m 0755 "$GATE" "$BACKUP"
tmp=$(mktemp /usr/local/bin/.swrlz-revision.XXXXXX)
trap 'rm -f "$tmp"' EXIT
install -o root -g root -m 0755 "$SRC" "$tmp"
/usr/bin/python3 -I -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$tmp"
sudo -u swrlz-deploy env SSH_ORIGINAL_COMMAND=swrlz-revision-capabilities "$tmp" | grep -Fx SWRLZ_REVISION_GATE_V1
mv -f "$tmp" "$GATE"
if ! sudo -u swrlz-deploy env SSH_ORIGINAL_COMMAND=swrlz-engine-check "$GATE"; then
    install -o root -g root -m 0755 "$BACKUP" "$GATE.restore"
    mv -f "$GATE.restore" "$GATE"
    echo SWRLZ_REVISION_GATE_ROLLBACK >&2
    exit 1
fi
echo SWRLZ_REVISION_GATE_INSTALLED
