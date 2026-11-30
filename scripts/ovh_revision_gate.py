#!/usr/bin/python3
"""Serialize existing OVH gate calls and add exact-main-revision transactions.

Runs as swrlz-deploy, never root. Existing gate remains sole privileged-action
authority. No shell interpolation, credentials, new sudo rules or network access.
"""
import fcntl
import os
import re
import subprocess
import sys
from pathlib import Path

SOURCE = Path("/srv/swrlz/source")
LOCK = Path("/var/lib/swrlz-revision-gate/checkout.lock")
LEGACY = Path("/usr/local/bin/swrlz-deploy-gate.pre-revision")
GIT = "/usr/bin/git"
PINNED = {
    "chat": "swrlz-chat-deploy",
    "engine-check": "swrlz-engine-browser-candidate",
    "engine-check-desktop": "swrlz-engine-browser-candidate-desktop",
    "engine-runtime": "swrlz-engine-runtime-deploy",
}
SHA = re.compile(r"[0-9a-f]{40}\Z")
# Explicit deployed inputs, rather than the entire shared repository. Reject a
# pinned release if a newer commit changed its own component's source.
CHAT_SCOPE = (
    "scripts/ovh_chat_preview_deploy.py", "scripts/ovh_wheely_deploy.py",
    "scripts/ovh_vision_stage.py", "scripts/ovh_vision_connect.py",
    "scripts/ovh_vision_runtime.py", "scripts/qa_vision_isolated.py",
    "scripts/ovh_vision_benchmark.py", "scripts/ovh_vision_warm_deploy.py",
    "scripts/ovh_vision_scheduler_deploy.py", "scripts/ovh_boot_metrics_inspect.py",
    "scripts/ovh_boot_metrics_admin.py", "scripts/test_ovh_boot_metrics_admin.py",
    "scripts/wheely.js", "scripts/wheely.css", "scripts/qa_wheely.py",
    "scripts/ovh_static_hosting.py", "infra/account-storage", ".deploy/account-storage",
    "hosting", "hf_space", "chat", "api", "swyrlz", "requirements.txt", "pyproject.toml",
)
ENGINE_SCOPE = (".deploy/engine-runtime/payload", ".deploy/engine-uv/payload")
ACTIVE_LOCK_FD = None

def git(*args):
    return subprocess.check_output([GIT, "-C", str(SOURCE), *args], text=True).strip()

def legacy(command, capture=False):
    env = dict(os.environ, SSH_ORIGINAL_COMMAND=command)
    p = subprocess.run([str(LEGACY)], env=env, stdout=subprocess.PIPE if capture else None,
                       pass_fds=(() if ACTIVE_LOCK_FD is None else (ACTIVE_LOCK_FD,)),
                       text=True, check=True)
    return p.stdout if capture else None

def clean():
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("Tracked source changes; refusing checkout mutation")

def transaction(action, sha):
    if action not in PINNED or not SHA.fullmatch(sha):
        raise RuntimeError("Invalid pinned operation")
    clean()
    receipt = legacy("swrlz-source-sync", capture=True).splitlines()
    heads = [line for line in receipt if SHA.fullmatch(line)]
    if "SWRLZ_SOURCE_SYNC_OK" not in receipt or len(heads) != 1:
        raise RuntimeError("Source synchronization receipt invalid")
    tip = heads[0]
    if git("rev-parse", "HEAD") != tip or git("rev-parse", "refs/remotes/origin/main") != tip:
        raise RuntimeError("Source synchronization does not match main")
    if git("rev-parse", "--verify", sha + "^{commit}") != sha:
        raise RuntimeError("Requested revision is not an exact commit")
    git("merge-base", "--is-ancestor", sha, tip)
    scope = CHAT_SCOPE if action == "chat" else ENGINE_SCOPE
    # An unrelated commit is permitted; a newer same-component input is not.
    git("diff", "--quiet", sha, tip, "--", *scope)
    clean()
    ref = git("rev-parse", "--abbrev-ref", "HEAD")
    if ref not in ("main", "HEAD"):
        raise RuntimeError("Unexpected deployment branch")
    try:
        git("checkout", "--quiet", "--detach", sha)
        if git("rev-parse", "HEAD") != sha:
            raise RuntimeError("Pinned checkout verification failed")
        print("SWRLZ_PINNED_SOURCE_OK " + sha, flush=True)
        legacy(PINNED[action])
        if git("rev-parse", "HEAD") != sha:
            raise RuntimeError("Deployment changed pinned source")
        clean()
        print("SWRLZ_PINNED_ACTION_OK " + sha, flush=True)
    finally:
        # Never discard unexpected tracked changes. Fail closed for investigation.
        clean()
        git("checkout", "--quiet", ref if ref == "main" else tip)
        if git("rev-parse", "HEAD") != tip:
            raise RuntimeError("Main checkout restoration failed")
        print("SWRLZ_PINNED_RESTORE_OK " + tip, flush=True)

def dispatch(command):
    if command == "swrlz-revision-capabilities":
        print("SWRLZ_REVISION_GATE_V1", flush=True)
        return
    if command.startswith("swrlz-pinned"):
        parts = command.split(" ")
        if len(parts) != 3 or parts[0] != "swrlz-pinned":
            raise RuntimeError("Invalid pinned command")
        transaction(parts[1], parts[2])
    else:
        legacy(command)

def main():
    global ACTIVE_LOCK_FD
    if os.geteuid() == 0:
        raise RuntimeError("Gate must run unprivileged")
    fd = os.open(LOCK, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        ACTIVE_LOCK_FD = fd
        dispatch(os.environ.get("SSH_ORIGINAL_COMMAND", ""))
    finally:
        ACTIVE_LOCK_FD = None
        os.close(fd)

if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print("SWRLZ_REVISION_GATE_FAILED " + type(e).__name__, file=sys.stderr, flush=True)
        sys.exit(1)
