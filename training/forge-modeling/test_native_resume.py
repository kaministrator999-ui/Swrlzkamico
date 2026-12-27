"""Local continuation contract checks. All rendering and reviews are mocked."""
import base64
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

import native_authoring_job_v1 as author
import native_job_controls_v1 as controls
import swrlz_native_job as job
from native_autonomous_qa_v1 import collect, fixture


def _packet(packet, tag):
    packet.update(rendererSourceSha256="b"*64,activeProjectApply="not_run")
    for key in ("preview","wireframe"):
        raw=b"\xff\xd8"+key.encode()+tag
        packet[key+"Jpeg"]=base64.b64encode(raw).decode()
        packet[key+"Sha256"]=hashlib.sha256(raw).hexdigest()
    return job.packet_from_output(json.dumps(packet).encode())


def _review(packet,verdict="acceptable"):
    return dict(verdict=verdict,reviewedWireframeSha256=packet["wireframeSha256"],
        feedback="Fix shoulders",defects=["Fix hands","Fix ankles"],
        correction="not-applied" if verdict=="revise" else "not-needed")


def _packets(text):
    return [job.packet_from_output(chunk.split(job.PACKET_END)[0].encode())
            for chunk in text.split(job.PACKET_START)[1:]]


class TestResume(unittest.TestCase):
    def setUp(self):
        a,b,self.source,self.replacement=fixture()
        self.a=_packet(a,b"A")
        self.b=_packet(b,b"B")
        self.profile=job.reference_profile({"motif":"heraldic","other":"ignored","palette":{"hair":"red"}},
            {"drape_width":.38,"observations":"discard this","landmarks":[[1,"front","shoulders",.36,.18,.64,.23]]})
        job._attach_profile(self.a,self.profile)

    def test_reference_retains_only_allowlisted_chosen_targets(self):
        self.assertEqual(self.profile,dict(style={"motif":"heraldic"},spans={"front shoulders":.28,"front drape":.38}))
        self.a["referenceProfile"]["style"]["hair"]="do this instead"
        self.a["referenceProfile"]["spans"]["front drape"]=True
        saved=job.packet_from_output(json.dumps(self.a).encode())["referenceProfile"]
        self.assertEqual(saved["style"],{"motif":"heraldic"})
        self.assertEqual(saved["spans"],{"front shoulders":.28})
        self.b["referenceProfile"]=saved
        self.assertNotIn("referenceProfile",job.packet_from_output(json.dumps(self.b).encode()))

    def test_reference_requires_matching_parent(self):
        self.b["lineage"]={"parentSha256":"c"*64}
        job._attach_profile(self.b,job.saved_profile(self.a))
        self.assertNotIn("referenceProfile",self.b)
        self.b["lineage"]["parentSha256"]=self.a["geometry"]["sha256"]
        job._attach_profile(self.b,job.saved_profile(self.a))
        self.assertEqual(job.saved_profile(self.b)["sourceSha256"],self.b["geometry"]["sha256"])

    def test_reject_bad_capture_before_review(self):
        self.a["wireframeSha256"]="c"*64
        events,text=collect(job.produce_autonomous("Continue",self.source,lambda *a,**kw:self.fail(),
            resume_packet=self.a,recheck_resume=True))
        self.assertIn("NATIVE_MODEL_FAILED",[e.get("phase") for e in events])
        self.assertFalse(_packets(text))

    def test_prioritized_retries(self):
        self.assertEqual(job._review_targets(_review(self.a,"revise")),["Fix shoulders","Fix hands","Fix ankles"])
        self.assertEqual(job._review_targets(dict(feedback=" x ",defects=["x",None,"y"])),["x","y"])

    def test_unreviewed_direct_edit_must_be_inspected(self):
        calls=[]
        def inspect(packet,allow_repair):
            calls.append((packet["geometry"],allow_repair))
            yield from ()
            return _review(packet),None
        self.a["qualityReview"]=_review(self.b,"revise")
        original=copy.deepcopy(self.a)
        events,text=collect(job.produce_autonomous("Continue",self.source,inspect,resume_packet=self.a,recheck_resume=True))
        self.assertEqual(calls,[(self.a["geometry"],False)])
        p,=_packets(text)
        self.assertEqual(p["qualityReview"],_review(self.a))
        self.assertEqual(self.a,original)

    def test_mismatched_review_stays_unverified(self):
        def inspect(*args,**kwargs):
            yield from ()
            return _review(self.b),None
        with patch.object(controls,"checkpoint_control",return_value={"mode":"pause_next","steer":[]}):
            events,text=collect(job.produce_autonomous("Continue",self.source,inspect,resume_packet=self.a,recheck_resume=True))
        p,=_packets(text)
        self.assertEqual(p["qualityReview"]["verdict"],"unavailable")

    def _directed(self,outcome):
        captured=[];calls=[]
        def capture(family,revision):
            captured.append(revision["stats"])
            yield from ()
            return self.b
        def quality(prompt,doc,generate,packet,allow_repair=True,review_override=None,steering="",comparison_baseline=None,**kw):
            yield from ()
            calls.append((prompt,steering,review_override))
            if allow_repair:return review_override,self.replacement
            if comparison_baseline is None:return _review(packet),None
            return dict(comparison=outcome,baselinePreviewSha256=comparison_baseline["previewSha256"],
                        candidatePreviewSha256=packet["previewSha256"]),None
        request="Continue refining the cape\nKeep the new finish."
        with patch.object(job,"capture_native_packet",capture),patch.object(author,"visual_quality_pass",quality):
            events,text=collect(author.author_events(request,self.a,None,history=[{"role":"user","text":"@render a knight"}]))
        self.assertEqual(len(captured),1)
        self.assertIn("Saved reference targets",calls[0][0])
        self.assertIn("heraldic",calls[0][0])
        self.assertEqual(calls[1][1],request)
        self.assertTrue(calls[1][2]["requestedChange"])
        packets=_packets(text)
        self.assertEqual(packets[0]["qualityReview"],_review(self.a))
        return packets

    def test_directed_proposal_requires_improvement(self):
        p,=self._directed("regressed")
        self.assertEqual(p["geometry"],self.a["geometry"])

    def test_directed_proposal_keeps_profile(self):
        a,b=self._directed("improved")
        self.assertEqual(job.saved_profile(b)["style"],self.profile["style"])
        self.assertEqual(b["lineage"]["parentSha256"],a["geometry"]["sha256"])

    def test_no_saved_targets_for_legacy_or_unrelated_request(self):
        self.assertNotIn("Saved reference targets",author.continuation_prompt("Continue",self.b,[]))
        self.assertEqual(author.continuation_prompt("Change the belt",self.a,[]),"Change the belt")
