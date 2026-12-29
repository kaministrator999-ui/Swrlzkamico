"""Renderer bindings must resolve exactly once in the sealed §E module."""
import contextlib
import io
import unittest
import swrlz_native_worker as worker


class CaptureContract(unittest.TestCase):
    source="stage.append(renderer2.domElement);const se336BaseCheckPart=checkPart;"+worker.CAPTURE_ANCHOR+"after();"

    def test_legacy_and_formatted(self):
        for text in (self.source,self.source.replace("=", " = ").replace(";", ";\n")):
            expected=text.replace("se460ModelView;","se460ModelView;"+worker.CAPTURE_PROBE)
            self.assertEqual(worker.capture_module(text.encode()),expected.encode())

    def test_reject_unknown_or_duplicate(self):
        for text in (self.source*2,self.source.replace("se460ModelView","other"),
                     self.source.replace("renderer2","other"),self.source.replace("checkPart","unknown"),
                     self.source+worker.CAPTURE_PROBE):
            with self.assertRaises(RuntimeError),contextlib.redirect_stderr(io.StringIO()):
                worker.capture_module(text.encode())


class SealedCapture(unittest.TestCase):
    def test_pack_and_receipt(self):
        from pathlib import Path
        payload=Path(__file__).resolve().parents[2]/".deploy/engine-runtime/payload"
        if not payload.is_dir():self.skipTest("Source payload unavailable")
        data=worker.build_capture_pack(payload)
        source,manifest,read=worker.capture_assets(data)
        self.assertEqual(source,"sealed-worker")
        self.assertEqual(worker.sha(read(worker.RUNTIME)),manifest["assets"][worker.RUNTIME]["sha256"])
        self.assertTrue(worker.capture_module(read(worker.RUNTIME)))
        with self.assertRaises(RuntimeError):read("not-in-seal")
        with self.assertRaises(RuntimeError):worker._pack_manifest(b"{}")
        with self.assertRaises(RuntimeError):worker._asset(b"stale",manifest["assets"]["modeler.html"])
