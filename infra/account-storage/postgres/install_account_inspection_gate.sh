#!/bin/bash
# Optional administrator-installed, fixed read-only GitHub inspection action.
# No sudo authorization is granted to swrlz-deploy.
set -Eeuo pipefail
test "$(id -u)" = 0
test "$#" = 1
test -f "$1" && test ! -L "$1"
GATE=/usr/local/bin/swrlz-deploy-gate
QA=/usr/local/libexec/swrlz-account-inspect.py
PY=/srv/swrlz/chat-venv/bin/python
test -x "$PY"
test -f "$GATE" && test ! -L "$GATE"
test "$(stat -c '%u' "$GATE")" = 0
test -z "$(find "$GATE" -maxdepth 0 -perm /022 -print)"
id swrlz-deploy >/dev/null
grep -Fq 'case "${SSH_ORIGINAL_COMMAND:-}" in' "$GATE"
test ! -e "$QA" && test ! -L "$QA"
test ! -e "$GATE.pre-account-inspection"
! grep -Fq 'swrlz-account-inspect)' "$GATE"
install -d -m 0755 -o root -g root /usr/local/libexec
/usr/bin/python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$1"
install -m 0644 -o root -g root "$1" "$QA"
tmp=$(mktemp /usr/local/bin/.swrlz-account-gate.XXXXXX)
trap 'rm -f "$tmp"' EXIT
/usr/bin/python3 -I - "$GATE" "$tmp" <<'PY'
from pathlib import Path
import sys
source=Path(sys.argv[1]).read_text()
anchor='case "${SSH_ORIGINAL_COMMAND:-}" in\n'
assert source.count(anchor)==1
line='  swrlz-account-inspect) exec /usr/bin/timeout 45 /srv/swrlz/chat-venv/bin/python -I /usr/local/libexec/swrlz-account-inspect.py ;;\n'
Path(sys.argv[2]).write_text(source.replace(anchor,anchor+line,1))
PY
chmod --reference="$GATE" "$tmp"
chown root:root "$tmp"
sh -n "$tmp"
cp -p "$GATE" "$GATE.pre-account-inspection"
mv -f "$tmp" "$GATE"
if ! sudo -u swrlz-deploy env SSH_ORIGINAL_COMMAND=swrlz-account-inspect "$GATE" >/dev/null; then
    cp -p "$GATE.pre-account-inspection" "$GATE.restore"
    mv -f "$GATE.restore" "$GATE"
    rm -f "$QA"
    echo "Account inspection gate self-test failed; gate restored." >&2
    exit 1
fi
echo SWRLZ_ACCOUNT_READONLY_GITHUB_GATE_OK
