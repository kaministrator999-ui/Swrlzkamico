#!/usr/bin/env python3
"""Deterministic local contract tests; never start resident inference or browser."""
import base64
import copy
import gzip
import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import swrlz_native_job as job
import native_job_controls_v1 as controls
from swrlz_native_geometry import build, validate


def packet(raw, stats):
    # The worker is mocked: no fake rendered image is represented as actual QA.
    return {
        "schema": "swrlz-native-production-packet-v1",
        "name": "QA test",
        "family": "authored",
        "geometry": stats,
        "renderer": "§E",
        "viewReceipts": [{"name": n} for n in ("front", "side", "rear", "three-quarter")],
        "previewJpeg": "",
        "wireframeJpeg": "",
        "modelGzip": base64.b64encode(gzip.compress(raw, mtime=0)).decode(),
        "textureReceipt": {"parts": 0},
        "previewSha256": stats["sha256"],
        "wireframeSha256": "b" * 64,
    }


def fixture():
    doc, stats, raw = build("cube")
    other = copy.deepcopy(doc)
    other["parts"][0]["position"][1] += 0.1
    next_stats, next_raw = validate(other)
    return packet(raw, stats), packet(next_raw, next_stats), {
        "family": "authored", "raw": raw, "stats": stats, "lineage": None
    }, {"family": "authored", "raw": next_raw, "stats": next_stats, "lineage": None}


def collect(events):
    stream = list(events)
    return stream, "".join(event.get("text", "") for event in stream if event.get("type") == "DELTA")


def run_case(mode=None, steering=False, rejects=0):
    first, second, source, replacement = fixture()
    captures = []
    reviews = []
    rid, tid = "fixture-native-123", "fixture-thread-456"
    if mode:
        controls.set_control(rid, tid, mode)
    if steering:
        controls.set_control(rid, tid, "steer", "Widen the guard, preserve the blade")
    def fake_capture(family, revision):
        assert family == "authored"
        captures.append(revision["stats"]["sha256"])
        yield {"type": "STATUS", "phase": "NATIVE_MODEL_RENDER", "reason": "TEST"}
        return copy.deepcopy(first if len(captures) == 1 else second)
    def fake_quality(packet_, allow_repair=True, review_override=None, steering="", comparison_baseline=None):
        if comparison_baseline is not None:
            assert not allow_repair and comparison_baseline["geometry"]==first["geometry"]
            return {"comparison":"improved","baselinePreviewSha256":comparison_baseline["previewSha256"],
                    "candidatePreviewSha256":packet_["previewSha256"]},None
        reviews.append((packet_["geometry"]["sha256"], allow_repair, review_override is not None, steering))
        if not allow_repair:
            verdict = "revise" if packet_["geometry"]["sha256"] == first["geometry"]["sha256"] else "acceptable"
            return {
                "verdict": verdict, "feedback": "Adjust structural guard",
                "defects": ["Guard armor overlaps poorly"] if verdict == "revise" else [],
                "reviewedWireframeSha256": packet_["wireframeSha256"],
                "correction": "not-applied" if verdict == "revise" else "not-needed"
            }, None
        assert review_override["verdict"] == "revise"
        if review_override['attempt']<=rejects:return review_override,None
        return review_override, replacement
        yield
    with patch.object(job, "capture_native_packet", fake_capture), patch.object(job.time,"sleep",lambda seconds:None):
        events, text = collect(job.produce_autonomous("Create ornate sword", source, fake_quality, rid, tid))
    control_events = [e.get("phase") for e in events if e.get("type") == "STATUS"]
    cp_events = [e for e in events if e.get("phase") == "NATIVE_MODEL_CHECKPOINT"]
    packets = []
    for chunk in text.split(job.PACKET_START)[1:]:
        raw = chunk.split(job.PACKET_END)[0]
        packets.append(json.loads(raw))
    assert len(packets) == len(cp_events)
    assert all(p["checkpoint"]["sourceSha256"] == p["geometry"]["sha256"] for p in packets)
    assert all(p["qualityReview"]["reviewedWireframeSha256"] == p["wireframeSha256"] for p in packets)
    assert all(p["checkpoint"]["number"] == n for n, p in enumerate(packets, 1))
    assert events[-1]["type"] == "COMPLETE"
    assert not any(e.get("type") == "FAILED" for e in events)
    if mode:
        assert len(packets) == 1 and len(captures) == 1 and len(reviews) == 1
        assert ("NATIVE_MODEL_PAUSED" if mode == "pause_next" else "NATIVE_MODEL_STOPPED") in control_events
        assert packets[0]["qualityReview"]["verdict"] == "revise"
    else:
        assert len(packets) == 2 and len(captures) == 2
        assert sum(r[1] for r in reviews)==rejects+1 and not reviews[-1][1]
        assert control_events.count("NATIVE_MODEL_REGRESSION_REJECTED")==rejects
        assert packets[0]["qualityReview"]["verdict"] == "revise"
        assert packets[1]["qualityReview"]["verdict"] == "acceptable"
        assert packets[1]["lineage"]["parentSha256"] == packets[0]["geometry"]["sha256"]
        assert packets[1]["lineage"]["changedPartIds"]
        if steering:
            assert reviews[1][3].strip() == "Widen the guard, preserve the blade"
    assert controls.checkpoint_control(rid, tid) == {"mode": "", "steer": []}
    assert job.strip_previous_packet(text).count(job.PACKET_START) == 0
    assert len(text.split(job.PACKET_START)) == len(packets) + 1
    return len(packets)


def renderer_vision_memory_guard_qa():
    """Ensure renderer's protected Vision lease is always released on abort."""
    import os
    from types import SimpleNamespace
    observations=[]
    token=object()
    vision=SimpleNamespace(
        RESIDENT=None,resident_pid=lambda:None,
        READY_FILE=SimpleNamespace(exists=lambda:False),
        BAD_FILE=SimpleNamespace(exists=lambda:False),
        GIB=1024**3,
        lease=lambda wait=0: observations.append(("lease",wait)) or token,
        release=lambda fd: observations.append(("release",fd is token)),
        available=lambda: int(2.9*1024**3))
    def safe_lock():
        return os.open(os.devnull,os.O_RDONLY)
    with patch.dict(sys.modules,{"swrlz_vision_runtime":vision}):
        with patch.object(job,"acquire_worker",safe_lock), patch.object(job,"_wait_render_headroom",lambda rt:iter(())):
            # Pressure appears after admission on both attempts. Each must release its lease.
            try:
                list(job.capture_native_packet("authored",None))
            except job.NativeMemoryPressure as exc:
                assert str(exc)=="NATIVE_RENDER_MEMORY_PRESSURE"
            else:
                raise AssertionError("Renderer admitted unsafe memory pressure")
    assert observations==[("lease",2),("release",True)]*2


def renderer_failure_diagnostics_qa():
    # Explicit, allowlisted stage receipt must survive, but arbitrary worker
    # error text and user-supplied paths must never reach the client.
    malicious={"code":"NATIVE_RENDER_VALIDATION","stage":"materials-load",
               "reason":"NEVER_ECHO_TOKEN_OR_SCENE_TEXT"}
    assert job.renderer_failure(json.dumps(malicious).encode(),1,"NATIVE_MODEL_WIREFRAME_READY")==(
        "NATIVE_RENDER_VALIDATION","materials-load")
    bad={"code":"PRIVATE_TRACE_OR_PROMPT","stage":"private/path"}
    assert job.renderer_failure(json.dumps(bad).encode(),-9,"NATIVE_MODEL_TEXTURE_UPLOAD")==(
        "NATIVE_RENDER_PROCESS_KILLED","textures-upload")
    assert job.renderer_failure(b"not json",1,"NATIVE_MODEL_BUILD")==(
        "NATIVE_RENDER_WORKER_EXIT","preflight")
    import swrlz_native_worker as worker
    assert worker.failure_code(MemoryError("private"))=="NATIVE_RENDER_MEMORY_PRESSURE"
    assert worker.failure_code(TimeoutError("private"))=="NATIVE_RENDER_TIMEOUT"
    assert worker.failure_code(RuntimeError("private"))=="NATIVE_RENDER_VALIDATION"
    assert {"materials-load","textures-upload","material-views"}<=worker._RENDER_STAGES
    width,height=worker.CAPTURE_VIEWPORT
    assert width==1080 and 640<=height<=720
    assert width*height<=int(1080*900*.8)
    # Viewport optimization MUST NOT weaken the 3 GiB abort guard.
    native_source=Path(job.__file__).read_text()
    assert native_source.count('vision_rt.available()<int(3*vision_rt.GIB)')>=2


def character_design_qa():
    from native_character_v1 import design,check_fit
    plan="slender duelist ponytail peach silver black gold cyan open none none average".split()
    prompt="short heavyset female knight with curly lilac hair, violet eyes, no mask, no cape, unarmed"
    for seed in range(20):
        choices,style,_,_=design(prompt,plan,seed)
        assert choices[:2]==["broad","knight"] and style=="curly"
        assert choices[4]=="lilac" and choices[7:]==["violet","open","none","none","short"]
        assert design(prompt,plan,seed)==design(prompt,plan,seed)
    assert len({design("female assassin",plan,i)[1] for i in range(20)})>=4
    from native_character_v1 import theme_for,THEMES
    for tag in ("frost","ember","grove","tide","night","sun","arcane","steel"):
        cue=THEMES[tag][0].split()[0]
        assert theme_for(cue)==tag
        for seed in range(4):
            v=design(cue+" character with silver hair, green eyes and red leather armor",plan,seed)[0]
            assert (v[4],v[5],v[7])==("silver","red","green")
    assert theme_for("frost assassin")=="frost"
    assert theme_for("forest knight")=="grove"
    try:check_fit({"face":{}},{"parts":[{"id":"face"},{"id":"stray"}]})
    except ValueError as exc:assert str(exc)=="UNREQUESTED_PART"
    else:raise AssertionError("unexpected component accepted")


def main():
    character_design_qa()
    renderer_vision_memory_guard_qa()
    renderer_failure_diagnostics_qa()
    assert run_case() == 2
    assert run_case(rejects=17) == 2
    assert run_case("pause_next") == 1
    assert run_case("stop_next") == 1
    assert run_case(steering=True) == 2
    print("SWRLZ_NATIVE_AUTONOMOUS_CHECKPOINT_QA_OK")


if __name__ == "__main__":
    main()
