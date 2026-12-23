"""Native deployment admission policy; does not load models or grant inference authority."""

def vision_preflight_mode(info,available_bytes,gib):
    """Admission only; a real native pixel review is still mandatory later."""
    if not info.get("weightsReady") or info.get("unhealthy"):return None
    if info.get("residentReady"):
        return "warm" if available_bytes>=int(3.5*gib) else None
    # The full cold loader already admits at 7 GiB. Do not confuse
    # the monitor's additional 128 MiB warm-resident margin with that floor.
    # An unhealthy, stale, starting, or unknown resident is not cold-ready.
    if info.get("stage")=="waiting_for_capacity" and not info.get("readyMarker"):
        if available_bytes>=7*gib:return "cold-eligible"
        if available_bytes>=int(5.5*gib):return "compact-eligible"
        # The next operation is geometry construction, NOT Vision loading.
        # Permit that independent stage to start with its own 3.5 GiB
        # admission; the later pixel review must still qualify for its profile
        # and pass the runtime guard, or deployment fails.
        if available_bytes>=int(3.5*gib):return "deferred-capacity"
    return None

def swap_snapshot(lines):
    """Swap is diagnostic only. The renderer and Vision need available RAM."""
    fields={"SwapTotal:":"swapTotalMiB","SwapFree:":"swapFreeMiB"}
    out={}
    for line in lines:
        row=line.split()
        if len(row)==3 and row[0] in fields and row[1].isdecimal() and row[2]=="kB":
            out[fields[row[0]]]=int(row[1])//1024
    return out


def wait_for_reference_capacity(read,minimum,*,sleep,samples=12):
    """Reject a persistent cold-start shortfall before touching the installed chat.

    A verified resident follows the existing warm branch. The normal startup
    guards, per-request admission and live pixel checks still run afterwards.
    """
    stable=0
    if samples<2:raise ValueError("Two or more capacity samples required")
    for n in range(samples):
        free,warm=read()
        needed=int(3.5*1024**3) if warm else minimum
        stable=stable+1 if free>=needed else 0
        if stable==2:break
        if n+1<samples:sleep(2)
    return {"case":"reference-capacity","availableMiB":free//1024**2,
            "requiredMiB":needed//1024**2,"residentReady":warm,
            "samples":n+1,"admitted":stable>=2}


def check_vision_preflight():
    gib=1024**3
    assert swap_snapshot(["SwapTotal: 134217728 kB","SwapFree: 104857600 kB",
                          "MemAvailable: 4096000 kB","SwapFree: invalid kB"])=={
                              "swapTotalMiB":131072,"swapFreeMiB":102400}
    assert swap_snapshot([])=={}
    initial=4496*1024**2
    for values,warm,expected in (([initial-1]*3,False,False),
                                 ([initial,initial-1,initial],False,False),
                                 ([initial-1,initial,initial],False,True),
                                 ([int(3.5*gib)]*2,True,True)):
        it=iter(values)
        result=wait_for_reference_capacity(lambda:(next(it),warm),initial,
                                           sleep=lambda _:None,samples=len(values))
        assert result["admitted"] is expected and result["samples"]==len(values)
    cold={"weightsReady":True,"unhealthy":False,"residentReady":False,
          "readyMarker":False,"stage":"waiting_for_capacity"}
    assert vision_preflight_mode(cold,int(7.077*gib),gib)=="cold-eligible"
    assert vision_preflight_mode(cold,7*gib,gib)=="cold-eligible"
    assert vision_preflight_mode(cold,7*gib-1,gib)=="compact-eligible"
    assert vision_preflight_mode(cold,int(5.5*gib),gib)=="compact-eligible"
    assert vision_preflight_mode(cold,int(5.5*gib)-1,gib)=="deferred-capacity"
    assert vision_preflight_mode(cold,int(3.5*gib)-1,gib) is None
    for override in ({"unhealthy":True},{"readyMarker":True},{"weightsReady":False},
                     {"stage":"loading"},{"stage":"failed"},{"stage":"prewarming"},
                     {"stage":"waiting_for_cpu"},{"stage":None}):
        assert vision_preflight_mode({**cold,**override},8*gib,gib) is None
    warm={**cold,"residentReady":True,"readyMarker":True,"stage":"ready"}
    assert vision_preflight_mode(warm,int(3.5*gib),gib)=="warm"
    assert vision_preflight_mode(warm,int(3.5*gib)-1,gib) is None
    assert vision_preflight_mode({**warm,"unhealthy":True},4*gib,gib) is None
    print("SWRLZ_NATIVE_VISION_PREFLIGHT_FIXTURES_OK",flush=True)

if __name__=="__main__":check_vision_preflight()
