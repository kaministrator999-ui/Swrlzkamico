#!/bin/bash
# Install only the separate fixed Vesper QA action; existing browser actions unchanged.
set -Eeuo pipefail
test "$(id -u)" = 0
test $# = 2
GATE=/usr/local/bin/swrlz-deploy-gate
QA=/usr/local/libexec/swrlz-vesper-browser-review.py
JS=/usr/local/libexec/swrlz-native-model-review.js
PY=/srv/swrlz/browser-venv/bin/python
test -f "$GATE" && test ! -L "$GATE" && test "$(stat -c %u "$GATE")" = 0
grep -Fq '# SWRLZ_ENGINE_GATE_V1' "$GATE"
grep -Fq 'swrlz-engine-browser-candidate-desktop)' "$GATE"
test -x /usr/bin/chromium && test -x "$PY"
sudo -u swrlz-deploy "$PY" -I -c 'import playwright.sync_api'
/usr/bin/python3 -I -c 'import ast,sys;ast.parse(open(sys.argv[1]).read())' "$1"
node --check "$2"
install -m 0644 -o root -g root "$1" "$QA.new"
install -m 0644 -o root -g root "$2" "$JS.new"
/usr/bin/python3 -I - "$GATE" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
a='case "${SSH_ORIGINAL_COMMAND:-}" in\n'
assert s.count(a)==1
b='  swrlz-engine-vesper-review-desktop) exec /usr/bin/timeout 420 /srv/swrlz/browser-venv/bin/python -I /usr/local/libexec/swrlz-vesper-browser-review.py candidate desktop ;;\n'
if 'swrlz-engine-vesper-review-desktop)' not in s:s=s.replace(a,a+b,1)
else:assert b in s
p.with_name(p.name+'.vesper-new').write_text(s)
PY
chmod 0755 "$GATE.vesper-new"
bash -n "$GATE.vesper-new"
test -e "$GATE.pre-vesper-review" || cp -p "$GATE" "$GATE.pre-vesper-review"
mv "$QA.new" "$QA"
mv "$JS.new" "$JS"
mv "$GATE.vesper-new" "$GATE"
echo SWRLZ_VESPER_REVIEW_INSTALLED
