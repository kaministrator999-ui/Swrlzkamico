#!/bin/bash
# OVH administrator only. Upgrade one root-owned fixed publisher, no service or sudoers changes.
set -Eeuo pipefail
test "$(id -u)" = 0
test "$#" = 1
SRC=$1
PUBLISH=/usr/local/sbin/swrlz-engine-publish
BACKUP=/usr/local/sbin/swrlz-engine-publish.pre-r09-eight-asset
GATE=/usr/local/bin/swrlz-deploy-gate
OLD=2f2a343996c2ab3097693152879ef43527aee94118d15fef6b419f56e7ecab9b
NEW=303f62e8c7e6ba531e5522c54429c60a60f40fdd1253583c99b7aaa946c1bbe4
for f in "$PUBLISH" "$GATE"; do
  test -f "$f" && test ! -L "$f" && test "$(stat -c %u "$f")" = 0
  mode=$(stat -c %a "$f"); (( (8#$mode & 022) == 0 ))
done
test -f "$SRC" && test ! -L "$SRC"
test "$(sha256sum "$SRC" | cut -d' ' -f1)" = "$NEW"
CURRENT=$(sha256sum "$PUBLISH" | cut -d' ' -f1)
if test "$CURRENT" = "$NEW"; then
  echo 'Already installed; verifying restricted check.'
  sudo -u swrlz-deploy env SSH_ORIGINAL_COMMAND=swrlz-engine-check "$GATE" | tee /dev/stderr | grep -Fx SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1
  exit 0
fi
if test "$CURRENT" != "$OLD"; then
  echo "Unrecognized installed engine publisher hash: $CURRENT; no changes made." >&2
  exit 1
fi
test ! -e "$BACKUP" && test ! -L "$BACKUP"
tmp=$(mktemp /usr/local/sbin/.swrlz-r09-publisher.XXXXXX)
restore=''
trap 'rm -f "$tmp" ${restore:+"$restore"}' EXIT
install -o root -g root -m 0755 "$SRC" "$tmp"
test "$(sha256sum "$tmp" | cut -d' ' -f1)" = "$NEW"
/usr/bin/python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$tmp"
# Check real read-only production state against existing root receipt before replacing the helper.
"$tmp" check | tee /dev/stderr | grep -Fx SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1
install -o root -g root -m 0755 "$PUBLISH" "$BACKUP"
test "$(sha256sum "$BACKUP" | cut -d' ' -f1)" = "$OLD"
mv -f "$tmp" "$PUBLISH"
if ! sudo -u swrlz-deploy env SSH_ORIGINAL_COMMAND=swrlz-engine-check "$GATE" | tee /dev/stderr | grep -Fx SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1; then
  restore=$(mktemp /usr/local/sbin/.swrlz-r09-restore.XXXXXX)
  install -o root -g root -m 0755 "$BACKUP" "$restore"
  mv -f "$restore" "$PUBLISH"
  echo 'Restricted check failed; previous publisher restored. No runtime deployed.' >&2
  exit 1
fi
echo SWRLZ_ENGINE_RUNTIME_EIGHT_ASSET_GATE_INSTALLED
