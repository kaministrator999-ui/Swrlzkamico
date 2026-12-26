"""Transaction primitive for trusted broker installation; caller holds all leases."""
import os
import tempfile
from pathlib import Path

def atomic_write(path, content):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".tuning-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o644)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def apply_transaction(path, content, reload_service, restart_service, healthy, rollback_healthy=None):
    """Callbacks are fixed trusted functions, never supplied by a request."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError("Unsafe override path")
    previous = path.read_bytes() if path.exists() else None
    try:
        if content is None:
            path.unlink(missing_ok=True)
        else:
            atomic_write(path, content)
        reload_service()
        restart_service()
        if not healthy():
            raise RuntimeError("Model health verification failed")
    except Exception as original:
        try:
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, previous)
            reload_service()
            restart_service()
            if not (rollback_healthy or healthy)():
                raise RuntimeError("Previous configuration unhealthy")
        except Exception as rollback:
            raise RuntimeError("Tuning failed; rollback failed") from rollback
        raise RuntimeError("Tuning failed; previous configuration restored") from original
