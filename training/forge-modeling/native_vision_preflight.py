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
        if available_bytes>=int(6.25*gib):return "compact-eligible"
        # The next operation is geometry construction, NOT Vision loading.
        # Permit that independent stage to start with its own 3.5 GiB
        # admission; the later pixel review must still qualify for its profile
        # and pass the runtime guard, or deployment fails.
        if available_bytes>=int(3.5*gib):return "deferred-capacity"
    return None

def check_vision_preflight():
    gib=1024**3
    cold={"weightsReady":True,"unhealthy":False,"residentReady":False,
          "readyMarker":False,"stage":"waiting_for_capacity"}
    assert vision_preflight_mode(cold,int(7.077*gib),gib)=="cold-eligible"
    assert vision_preflight_mode(cold,7*gib,gib)=="cold-eligible"
    assert vision_preflight_mode(cold,7*gib-1,gib)=="compact-eligible"
    assert vision_preflight_mode(cold,int(6.25*gib),gib)=="compact-eligible"
    assert vision_preflight_mode(cold,int(6.25*gib)-1,gib)=="deferred-capacity"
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
