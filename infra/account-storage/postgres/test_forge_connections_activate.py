"""Offline release tests; never touch production or service credentials."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import forge_connections_activate as release

STATION = b"""# AGENT_GRANT_IS_PROJECT_ONLY
_ovh_agent.install(app, _legacy_account_session, account_chat_store.load_login)
"""

class ReleaseTests(unittest.TestCase):
    def test_exact_registration_patch(self):
        result = release.patch_station(STATION)
        self.assertIn(b"install_station(app", result)
        self.assertIn(b"AGENT_GRANT_IS_PROJECT_ONLY", result)
        self.assertNotIn(release.ANCHOR.encode(), result)
        for bad in (b"", STATION+STATION, STATION.replace(b"AGENT_GRANT_IS_PROJECT_ONLY", b"")):
            with self.assertRaises(RuntimeError):
                release.patch_station(bad)

    def test_unapproved_activation_refuses_before_mutation(self):
        with patch.object(release, "APPROVAL", None), patch.object(release, "prepare") as prepare:
            with self.assertRaisesRegex(RuntimeError, "acceptance absent"):
                release.activate()
            prepare.assert_not_called()

    def test_pinned_candidate_and_live_drift(self):
        with tempfile.TemporaryDirectory() as root:
            live = Path(root)/"live"
            source = Path(root)/"source"
            live.mkdir()
            source.mkdir()
            (live/"station.py").write_bytes(STATION)
            migration = b"-- fixture\n"
            (source/"004_agent_grants.sql").write_bytes(migration)
            candidates = {}
            originals = {}
            for name in release.CANDIDATE:
                data = b"# fixture\n"
                (source/name).write_bytes(data)
                candidates[name] = release.blob(data)
                if name in release.OLD:
                    old = b"# existing fixture\n"
                    (live/name).write_bytes(old)
                    originals[name] = release.blob(old)
            with patch.multiple(release, STATION=hashlib.sha256(STATION).hexdigest(),
                                CANDIDATE=candidates, OLD=originals,
                                MIGRATION=release.blob(migration)):
                before, updates = release.prepare(live, source)
                self.assertEqual(len(updates), len(candidates)+1)
                self.assertEqual(len(before), len(originals)+1)
                self.assertEqual((live/"station.py").read_bytes(), STATION)
                (source/"forge_connections.html").write_bytes(b"changed")
                with self.assertRaisesRegex(RuntimeError, "Candidate drift"):
                    release.prepare(live, source)

    def test_lazy_registration_does_not_read_storage(self):
        from fastapi import FastAPI
        from forge_connection_runtime import install_station
        from unittest.mock import Mock
        factory = Mock(side_effect=RuntimeError("service credentials unavailable"))
        app = FastAPI()
        install_station(app, station_store=factory,
                        legacy_authenticate=lambda request: (None, None),
                        load_login=lambda sid: None)
        factory.assert_not_called()

if __name__ == "__main__":
    unittest.main()
