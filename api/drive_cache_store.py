"""Private, revision-addressed Drive cache storage. No OAuth tokens are persisted."""
from __future__ import annotations
import os, hashlib, json, tempfile, fcntl, re
from pathlib import Path
from contextlib import contextmanager

def root():
    return Path(os.environ.get("SWRLZ_DRIVE_CACHE_DIR", "/var/lib/swrlz/drive-cache"))

def key(value):
    return hashlib.sha256(str(value).encode()).hexdigest()

class DriveCache:
    def __init__(self, account, drive_subject, scope):
        if not account or not drive_subject or scope not in ("full", "limited"):
            raise ValueError("Verified account, Drive identity and scope required")
        self.path = root() / key(account) / key(drive_subject) / scope
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.assets = self.path / "assets"
        self.assets.mkdir(mode=0o700, exist_ok=True)

    @contextmanager
    def lock(self, name):
        with open(self.path / (key(name)+".lock"), "a+b") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def atomic(self, path, chunks, expected_size=None, expected_hash=None):
        fd, tmp = tempfile.mkstemp(dir=path.parent)
        try:
            digest = hashlib.sha256()
            size = 0
            with os.fdopen(fd, "wb") as f:
                for chunk in chunks:
                    size += len(chunk)
                    if expected_size is not None and size > expected_size:
                        raise ValueError("Asset exceeds declared size")
                    digest.update(chunk)
                    f.write(chunk)
                if expected_size is not None and size != expected_size:
                    raise ValueError("Asset size mismatch")
                if expected_hash and digest.hexdigest() != expected_hash.lower():
                    raise ValueError("Asset checksum mismatch")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
            return digest.hexdigest()
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def manifest(self):
        try:
            return json.loads((self.path / "manifest.json").read_text())
        except FileNotFoundError:
            return {"files": {}, "cursor": None}

    def save_manifest(self, value):
        self.atomic(self.path / "manifest.json", [json.dumps(value, separators=(",", ":")).encode()])

    def asset_path(self, file_id, version):
        return self.assets / key(json.dumps([file_id, version]))

    def fetch_asset(self, metadata, download, revalidate):
        size = int(metadata["size"])
        limit = int(os.environ.get("SWRLZ_DRIVE_CACHE_MAX_FILE_BYTES", str(200*1024*1024)))
        if not 0 < size <= limit or not metadata.get("version") or metadata.get("trashed"):
            raise ValueError("Invalid or oversized asset")
        checksum = metadata.get("sha256Checksum", "")
        if not re.fullmatch(r"[a-fA-F0-9]{64}", checksum):
            raise ValueError("Drive SHA-256 required")
        path = self.asset_path(metadata["id"], metadata["version"])
        with self.lock("asset:"+path.name):
            if path.is_file() and path.stat().st_size == size:
                with path.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() == checksum.lower():
                        return path
            def checked():
                yield from download()
                after = revalidate()
                if any(after.get(k) != metadata.get(k) for k in ("id","version","size","sha256Checksum")) or after.get("trashed"):
                    raise ValueError("Drive revision changed during download")
            self.atomic(path, checked(), size, checksum)
            return path
