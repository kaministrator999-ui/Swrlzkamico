"""Benchmark orchestration; caller must hold inference leases and verify applied ID."""
import time
import statistics
import threading

SUITE = "coder-fixed-v1"
PROMPTS = (
    "Write a Python function that merges two sorted lists. Include code only.",
    "Explain the difference between a process and a thread in 100 words.",
    "Write a Python function that validates a balanced bracket string.",
)

def run_coder(store, config_id, environment, complete, applied_id, resources=None):
    if applied_id() != config_id:
        raise ValueError("Configuration is not active")
    samples = []
    started = time.monotonic()
    observations = []
    stop = threading.Event()
    sampling_errors = []
    def observe():
        try:
            while not stop.is_set():
                observations.append(resources())
                stop.wait(0.25)
        except Exception as exc:
            sampling_errors.append(exc)
    sampler = None
    if resources:
        observations.append(resources())
        sampler = threading.Thread(target=observe,daemon=True)
        sampler.start()
    try:
        for prompt in PROMPTS:
            if applied_id() != config_id:
                raise RuntimeError("Configuration changed during benchmark")
            result = complete({"prompt":prompt,"n_predict":128,"temperature":0,"seed":42,"cache_prompt":False})
            if resources: observations.append(resources())
            timings = result["timings"]
            samples.append((float(timings["prompt_per_second"]),float(timings["predicted_per_second"])))
        if applied_id() != config_id:
            raise RuntimeError("Configuration changed during benchmark")
        metrics = {"prompt_tokens_per_second":statistics.median(x[0] for x in samples),
                   "generation_tokens_per_second":statistics.median(x[1] for x in samples),
                   "elapsed_seconds":time.monotonic()-started,"samples":len(samples)}
        stop.set()
        if sampler: sampler.join()
        if sampling_errors: raise RuntimeError('Resource sampling failed') from sampling_errors[0]
        if resources: observations.append(resources())
        if observations:
            for key in ("ram_used_bytes","swap_used_bytes"):
                metrics["max_sampled_"+key]=max(x[key] for x in observations)
            for key in ("swap_in_bytes","swap_out_bytes"):
                metrics[key]=max(0,observations[-1][key]-observations[0][key])
        return store.record(config_id,SUITE,environment,metrics,"completed")
    except Exception:
        store.record(config_id,SUITE,environment,{"elapsed_seconds":time.monotonic()-started,"samples":len(samples)},"failed")
        raise
    finally:
        stop.set()
        if sampler: sampler.join()
