"""Root-owned installation only. Invoked under existing broker leases."""
import json
import os
import stat
import subprocess
import time
import urllib.request
from pathlib import Path
from tuning_systemd import render_coder_dropin
from tuning_transaction import apply_transaction

UNIT = "swrlz-inference.service"
BASELINE = Path("/etc/swrlz-owner-control/coder-factory-argv.json")
DROPIN = Path("/etc/systemd/system/swrlz-inference.service.d/99-owner-tuning.conf")

def trusted_baseline():
    fd = os.open(BASELINE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077 or info.st_size > 16384:
            raise RuntimeError("Untrusted factory configuration")
        argv = json.load(stream)
    if not isinstance(argv, list) or not argv or not all(isinstance(x,str) for x in argv):
        raise RuntimeError("Invalid factory configuration")
    return argv

def reload_service():
    subprocess.run(["/usr/bin/systemctl","daemon-reload"],check=True,timeout=15)

def restart_service():
    subprocess.run(["/usr/bin/systemctl","restart",UNIT],check=True,timeout=90)

def healthy():
    from tuning_live import NoRedirect
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    deadline = time.monotonic()+600
    while time.monotonic()<deadline:
        try:
            with opener.open("http://127.0.0.1:16947/health",timeout=2) as response:
                if response.status==200 and json.loads(response.read(4096)).get("status")=="ok":
                    return True
        except (OSError,ValueError):
            pass
        time.sleep(1)
    return False

def apply_coder(settings):
    if os.geteuid()!=0:
        raise RuntimeError("Root-owned broker required")
    parent = DROPIN.parent.stat()
    if parent.st_uid!=0 or parent.st_mode & 0o022 or DROPIN.parent.is_symlink():
        raise RuntimeError("Untrusted drop-in directory")
    try:
        if "ram_mib" in settings:
            total = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:"))) // 1024
            if settings["ram_mib"] > total - max(2048, total // 5):
                raise ValueError("RAM allowance exceeds safe host budget")
        content = render_coder_dropin(trusted_baseline(),settings) if settings else None
        apply_transaction(DROPIN,content,reload_service,restart_service,lambda: healthy() and verify_applied(settings)>0,rollback_healthy=healthy)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        raise RuntimeError("Configuration application failed") from exc

def verify_applied(settings):
    """Verify actual argv and effective swap limit, not dashboard state."""
    from tuning_runtime import coder_arguments
    expected = coder_arguments(trusted_baseline(),settings)
    pid = int(subprocess.check_output(["/usr/bin/systemctl","show",UNIT,"-p","MainPID","--value"],timeout=5))
    if pid <= 0:
        raise RuntimeError("Inference process unavailable")
    actual = Path("/proc",str(pid),"cmdline").read_bytes().rstrip(b"\0").split(b"\0")
    if actual != [os.fsencode(x) for x in expected]:
        raise RuntimeError("Running arguments do not match configuration")
    if "ram_mib" in settings:
        effective_ram = subprocess.check_output(["/usr/bin/systemctl","show",UNIT,"-p","MemoryMax","--value"],timeout=5,text=True).strip()
        if effective_ram != str(settings["ram_mib"]*1048576):
            raise RuntimeError("Effective RAM limit does not match")
    if "swap_mib" in settings:
        effective = subprocess.check_output(["/usr/bin/systemctl","show",UNIT,"-p","MemorySwapMax","--value"],timeout=5,text=True).strip()
        if effective != str(settings["swap_mib"]*1048576):
            raise RuntimeError("Effective swap limit does not match")
    return pid

def benchmark_coder(settings):
    from tuning_benchmark import run_coder
    from tuning_live import complete
    from tuning_resources import resources
    from tuning_store import canonical
    import hashlib
    ident=hashlib.sha256(canonical(["coder",settings]).encode()).hexdigest()
    pid=verify_applied(settings)
    class Result:
        receipt = None
        def record(self, config_id, suite, environment, metrics, status):
            self.receipt = dict(config_id=config_id,suite=suite,environment=environment,metrics=metrics,status=status)
            return self.receipt
    def active():
        return ident if verify_applied(settings)==pid else None
    result = Result()
    try:
        return run_coder(result,ident,{"pid":pid,"cpu_count":os.cpu_count()},complete,active,resources)
    except Exception:
        if result.receipt is not None and result.receipt["status"] == "failed":
            return result.receipt
        raise

def factory_values():
    from tuning_runtime import FLAGS, ALIASES
    argv = trusted_baseline()
    values = {}
    reverse = {v:k for k,v in FLAGS.items()}
    for i,arg in enumerate(argv):
        flag,eq,value = arg.partition("=")
        key = reverse.get(ALIASES.get(flag,flag))
        if key:
            values[key] = int(value if eq else argv[i+1])
    # Read limits only while the factory configuration is in effect.
    if not DROPIN.exists():
        for key,prop in (("ram_mib","MemoryMax"),("swap_mib","MemorySwapMax")):
            raw = subprocess.check_output(["/usr/bin/systemctl","show",UNIT,"-p",prop,"--value"],timeout=5,text=True).strip()
            if raw.isdecimal() and int(raw)%1048576==0:
                values[key]=int(raw)//1048576
            elif raw == "infinity":
                values[key]="Unlimited"
        if values.get("ram_mib") == "Unlimited":
            current = subprocess.check_output(["/usr/bin/systemctl","show",UNIT,"-p","MemoryCurrent","--value"],timeout=5,text=True).strip()
            if current.isdecimal() and int(current)>0:
                values["observed_ram_mib"]=(int(current)+1048575)//1048576
    return values
