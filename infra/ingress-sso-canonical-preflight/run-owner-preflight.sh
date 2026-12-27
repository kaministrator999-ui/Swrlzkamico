#!/bin/bash
set -euo pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [[ $(id -u) != 0 ]]; then echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: RUN_WITH_SUDO'; exit 1; fi
if ! command -v python3 >/dev/null || ! command -v openssl >/dev/null || ! command -v curl >/dev/null || ! command -v nginx >/dev/null; then echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: MISSING_SYSTEM_DEPENDENCY'; exit 1; fi
cd "$HERE"
if [[ $(stat -c %u -- "$HERE") != 0 ]] || [[ -n $(find "$HERE" -maxdepth 2 \( ! -user root -o -perm /022 -o -type l \) -print -quit) ]]; then echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: ROOT_OWNED_VERIFIED_EXTRACTION_REQUIRED'; exit 1; fi
sha256sum -c SOURCE_SHA256SUMS >/dev/null || { echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: PACKAGE_SOURCE_HASH_MISMATCH'; exit 1; }
# Never import code directly from a user-writable extraction as root. Copy only
# checksum-pinned source and wheel files to a fresh root-owned private folder.
WORK=$(mktemp -d /var/tmp/swrlz-auth-owner.XXXXXXXX)
cleanup() { rm -rf -- "$WORK"; }
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
chmod 0700 "$WORK"
for f in gateway.py private_canonical.py engine-pins.json SOURCE_SHA256SUMS; do install -m 0600 -- "$f" "$WORK/$f"; done
if [[ -d wheelhouse ]]; then install -m 0600 -- WHEEL_SHA256SUMS requirements-offline.txt "$WORK/"; sha256sum -c WHEEL_SHA256SUMS >/dev/null || { echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: WHEEL_HASH_MISMATCH'; exit 1; }; mkdir -m 0700 "$WORK/wheelhouse"; find wheelhouse -maxdepth 1 -type f -name '*.whl' -print0 | while IFS= read -r -d '' f; do install -m 0600 -- "$f" "$WORK/wheelhouse/$(basename "$f")"; done; fi
cd "$WORK"; if [[ -d wheelhouse ]]; then sha256sum -c WHEEL_SHA256SUMS >/dev/null || { echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: COPIED_WHEEL_HASH_MISMATCH'; exit 1; }; fi
sha256sum -c SOURCE_SHA256SUMS >/dev/null || { echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: COPIED_SOURCE_HASH_MISMATCH'; exit 1; }
PY=python3
if ! python3 -I -c 'import aiohttp; assert aiohttp.__version__=="3.14.5"' 2>/dev/null; then
 if [[ ! -d wheelhouse ]] || ! python3 -m venv "$WORK/venv" >/dev/null 2>&1 || ! "$WORK/venv/bin/python" -m pip install --no-index --find-links "$WORK/wheelhouse" --only-binary=:all: --require-hashes -r "$WORK/requirements-offline.txt" >/dev/null 2>&1; then echo 'PRIVATE_CANONICAL_PREFLIGHT_STOP: OFFLINE_TESTED_AIOHTTP_UNAVAILABLE'; exit 1; fi
 PY="$WORK/venv/bin/python"
fi
# Clean runtime, no inherited Python search path; module imports from root-owned work.
env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin LANG=C.UTF-8 HOME="$WORK" SWRLZ_STAGE_PARENT="$WORK" timeout 120 "$PY" "$WORK/private_canonical.py"
