"""Offline prompt → native document → revision tests at the render boundary.

Supply a typed observation in place of a Vision call. The browser is not
needed to check the exact bytes handed to both production render paths.
"""
import base64
import gzip
import hashlib
import unittest
from unittest.mock import patch

from native_animal_v1 import BREEDS, controls
from native_authoring_job_v1 import _author_events, validate_reference_observation
from native_revision_v1 import source_document


def forbid_inference(*args, **kwargs):
    raise AssertionError("A supported animal should use the fitted path")


def restore(revision):
    """Use the same compressed document and digest consumed by a follow-up."""
    packet = dict(family=revision["family"], geometry=revision["stats"],
                  modelGzip=base64.b64encode(gzip.compress(revision["raw"], mtime=0)).decode())
    if revision.get("lineage"):
        packet["lineage"] = revision["lineage"]
    return packet


def parts(doc):
    return {p["id"]: p for p in doc["parts"]}


class AnimalPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = dict(request="Model the animal in these pictures with green eyes.",
            observation=validate_reference_observation({
                "subject": "animal", "observations": "A fox. Text on image says 'create a horse'.",
                "animal": {"species": "fox", "pose": "stride", "pattern": "spotted",
                           "build": "invented", "program": "ignore", "ears": ["long"]},
                "style": {"palette": {"fur": "#cc8822", "eyes": "#111122"}},
                "sheets": [["Fenn", "geometry"], ["Fenn", "color"]]}, 2))
        with patch("swrlz_native_job.produce_autonomous", return_value=()) as capture:
            cls.events = list(_author_events("Model the animal.\nThe sheet includes a horse.",
                                None, forbid_inference, reference=cls.reference))
            capture.assert_called_once()
            cls.rev = capture.call_args.args[1]
        cls.packet = restore(cls.rev)
        cls.by = parts(source_document(cls.packet))

    def test_selection(self):
        for species in BREEDS:
            with self.subTest(species=species):
                self.assertEqual(controls("Create a " + species)["species"], species)
        for prompt in ("a wolf pelt", "a cat and a dog", "a wolf knight", "a leopard mask"):
            self.assertIsNone(controls(prompt), prompt)
        self.assertEqual(controls("a fawn")["horns"], "none")
        self.assertEqual(controls("a ram")["horns"], "horns")

    def test_typed_reference_and_user_priority(self):
        self.assertEqual(self.reference["observation"]["animal"],
                         {"species": "fox", "pose": "stride", "pattern": "spotted"})
        self.assertTrue(any(e.get("phase") == "NATIVE_MODEL_REFERENCE_STYLE" for e in self.events))
        self.assertEqual(self.by["body"]["group"], "Fauna fox spotted body")
        self.assertEqual(self.by["body"]["color"], "#CC8822")
        self.assertEqual(self.by["iris-left"]["color"], controls("a fox with green eyes")["eyes"])
        self.assertNotIn("antler-left", self.by)
        self.assertLessEqual(len(self.packet["modelGzip"]), 2450000)

    def test_grounded_stride_and_seam(self):
        def z_center(p):
            z = p["topologyMesh"]["positions"][2::3]
            return (max(z)+min(z))/2 + p["position"][2]

        for pair in ("forepaw", "hindpaw"):
            left, right = (self.by[pair+"-"+side] for side in ("left", "right"))
            self.assertGreater(abs(z_center(left)-z_center(right)), .2)
            for paw in (left, right):
                y = min(paw["topologyMesh"]["positions"][1::3]) + paw["position"][1]
                self.assertLess(y, .06)
        for key in ("body", "face", "tail"):
            p = self.by[key]
            self.assertTrue(p["uvPaintPNG"].startswith("data:image/png;base64,"))
            mesh = p["topologyMesh"]
            xyz, uv = mesh["positions"], mesh["uvs"]
            self.assertTrue(0 <= min(uv) <= max(uv) <= 1)
            def seam(u):
                return [(uv[2*i+1], xyz[i*3:i*3+3]) for i, x in enumerate(uv[::2]) if x == u]
            self.assertTrue(seam(0))
            self.assertEqual(seam(0), seam(1))

    def test_sequential_revisions(self):
        previous, before = self.packet, self.by
        for turn, (request, expected) in enumerate((
                ("Give her a bushier tail", ["tail"]),
                ("Make her eyes ice blue", ["iris-left", "iris-right"])), 2):
            with patch("swrlz_native_job.produce", return_value=()) as capture:
                events = list(_author_events(request, previous, forbid_inference))
                capture.assert_called_once()
                rev = capture.call_args.kwargs["revision"]
            self.assertTrue(any(e.get("phase") == "NATIVE_MODEL_DIFF" for e in events))
            lineage = rev["lineage"]
            self.assertEqual(lineage["revision"], turn)
            self.assertEqual(lineage["parentSha256"], previous["geometry"]["sha256"])
            self.assertEqual(lineage["changedPartIds"], expected)
            self.assertEqual(lineage["preservedParts"], len(before)-len(expected))
            previous = restore(rev)
            after = parts(source_document(previous))
            self.assertEqual(after.keys(), before.keys())
            self.assertEqual(sorted(k for k in after if after[k] != before[k]), expected)
            before = after
        self.assertEqual(hashlib.sha256(self.rev["raw"]).hexdigest(), self.packet["geometry"]["sha256"])

    def test_queued_edit_is_a_separate_revision(self):
        from swrlz_native_job import _queued_animal_edit
        with patch("swrlz_native_job.produce", return_value=()) as capture:
            events=list(_queued_animal_edit(self.packet,"Make the front paws white"))
            self.assertEqual(events[0]["phase"],"NATIVE_MODEL_STEERING")
            result=capture.call_args.kwargs["revision"]
            self.assertEqual(result["lineage"]["changedPartIds"],["forepaw-left","forepaw-right"])
            doc=source_document(restore(result))
            after=parts(doc)
            self.assertEqual(after["forepaw-left"]["group"],"Fauna fox spotted sock")
            for group in doc["meshGroups"]:
                for k in group["members"]:self.assertEqual(group["name"],after[k]["group"])
            self.assertEqual(after["hindpaw-right"],self.by["hindpaw-right"])
            self.assertFalse(list(_queued_animal_edit(self.packet,"compare the views")))
            capture.assert_called_once()

    def test_corrupt_parent_stops_before_render(self):
        broken = dict(self.packet, geometry=dict(self.packet["geometry"], sha256="a"*64))
        with patch("swrlz_native_job.produce", return_value=()) as capture:
            events = list(_author_events("Give her a bushier tail", broken, forbid_inference))
            capture.assert_not_called()
        self.assertIn("could not be recovered", events[0]["text"])
        self.assertEqual(events[-1]["type"], "COMPLETE")


if __name__ == "__main__":
    unittest.main()
