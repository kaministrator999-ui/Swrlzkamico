"""Live Coder benchmark transport. Caller must hold verified exclusive leases."""
import json
import urllib.request
from tuning_benchmark import run_coder
from tuning_resources import resources

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def complete(body):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    request=urllib.request.Request("http://127.0.0.1:16947/completion",
        data=json.dumps(body,allow_nan=False).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    with opener.open(request,timeout=180) as response:
        raw=response.read(1048577)
        if len(raw)>1048576: raise ValueError("Completion response too large")
        result=json.loads(raw)
    if not isinstance(result,dict) or not isinstance(result.get("timings"),dict):
        raise ValueError("Missing inference timings")
    return result

def benchmark_under_lease(store,config_id,environment,applied_id):
    return run_coder(store,config_id,environment,complete,applied_id,resources)
