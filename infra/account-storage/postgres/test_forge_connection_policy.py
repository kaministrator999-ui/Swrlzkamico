"""Isolated capability contract tests; no real account or browser credentials."""
import copy
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from forge_connection_policy import Grants, Denied, Conflict, ACCESS_TTL, QA_TTL, IDLE_TTL

OWNER = uuid.uuid4()
OTHER = uuid.uuid4()
P1 = "1" * 32
P2 = "2" * 32
AGENT = "/api/forge/agent/project"
QA_PROJECT = "/api/forge/qa/project"

class MemoryCAS:
    def __init__(self):
        self.owners = {OWNER.hex, OTHER.hex}
        self.rows = {}
        self.lock = threading.Lock()
    def exists(self, owner):
        return owner in self.owners
    def read(self, owner):
        with self.lock:
            return copy.deepcopy(self.rows.get(owner, (0, {})))
    def cas(self, owner, version, rows):
        with self.lock:
            if owner not in self.owners:
                raise Denied("Owner removed")
            if self.rows.get(owner, (0, {}))[0] != version:
                raise Conflict()
            self.rows[owner] = (version + 1, copy.deepcopy(rows))

class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.t = 1000
        self.store = MemoryCAS()
        self.g = Grants(self.store, lambda: self.t)
    def issue(self, **kw):
        return self.g.issue(OWNER, **kw)
    def codex(self, persistent=True, write=False):
        return self.issue(kind="codex", projects=[P1], scopes=["project.read"] +
                          (["project.write"] if write else []), persistent=persistent)
    def qa(self):
        return self.issue(kind="chromium", projects=[P1], scopes=["qa.view"])
    def check(self, a, method="GET", path=AGENT, project=P1):
        return self.g.authorize(a["accessToken"], method=method, path=path, project=project)
    def denied(self, a, method="GET", path=AGENT, project=P1):
        with self.assertRaises(Denied):
            self.check(a, method, path, project)

    def test_qa_read_only_exact_routes(self):
        a = self.qa()
        self.assertIsNone(a["refreshToken"])
        self.check(a, path=QA_PROJECT)
        for method in ("POST", "PUT", "PATCH", "DELETE", "HEAD"):
            self.denied(a, method, QA_PROJECT)
        for path in (AGENT, "/api/account/me", "/api/account/profile", "/api/forge/qa/project/../project"):
            self.denied(a, path=path)
        self.denied(a, path=QA_PROJECT, project=P2)
        self.denied(a, path=QA_PROJECT, project=None)
        with self.assertRaises(Denied):
            self.issue(kind="chromium", projects=[P1], scopes=["qa.view"], persistent=True)
        with self.assertRaises(Denied):
            self.issue(kind="chromium", projects=[P1], scopes=["qa.view","project.write"])
        self.t += QA_TTL
        self.denied(a, path=QA_PROJECT)

    def test_persistent_rotation_restart_and_revocation(self):
        a = self.codex()
        self.check(a)
        self.denied(a, "PUT")
        self.denied(a, path=QA_PROJECT)
        self.t += ACCESS_TTL
        self.denied(a)
        # Reconstruct service, using same durable store contract.
        self.g = Grants(self.store, lambda: self.t)
        b = self.g.rotate(a["refreshToken"])
        self.check(b)
        self.assertEqual(a["grantId"], b["grantId"])
        self.denied(a)
        with self.assertRaises(Denied):
            self.g.rotate(a["refreshToken"])
        with self.assertRaises(Denied):
            self.g.revoke(OTHER, b["grantId"])
        self.g.revoke(OWNER, b["grantId"])
        self.denied(b)
        with self.assertRaises(Denied):
            self.g.rotate(b["refreshToken"])
        self.assertEqual(self.g.list(OWNER), [])

    def test_selected_project_and_scope_preserved(self):
        a = self.codex(write=True)
        self.check(a, "PUT")
        self.denied(a, "PUT", project=P2)
        self.denied(a, path="/api/account/me")
        b = self.g.rotate(a["refreshToken"])
        self.check(b, "PUT")
        self.denied(b, "PUT", project=P2)
        self.assertEqual(b["scopes"], a["scopes"])
        self.assertEqual(b["projects"], a["projects"])

    def test_tokens_not_stored_or_listed(self):
        a = self.codex()
        _, rows = self.store.read(OWNER.hex)
        for token in (a["accessToken"], a["refreshToken"]):
            self.assertNotIn(token, repr(rows))
            self.assertNotIn(token, repr(self.g.list(OWNER)))
        self.assertNotIn("accessDigest", repr(self.g.list(OWNER)))
        self.assertNotIn("refreshDigest", repr(self.g.list(OWNER)))

    def test_rotation_single_use_under_concurrency(self):
        a = self.codex()
        def attempt(_):
            try:
                return self.g.rotate(a["refreshToken"])
            except Denied:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(attempt, range(2)))
        self.assertEqual(sum(r is not None for r in replies), 1)

    def test_idle_cutoff_owner_removal_and_temporary(self):
        a = self.codex()
        self.t += IDLE_TTL
        with self.assertRaises(Denied):
            self.g.rotate(a["refreshToken"])
        b = self.codex(persistent=False)
        self.assertIsNone(b["refreshToken"])
        self.check(b)
        self.store.owners.remove(OWNER.hex)
        self.denied(b)

if __name__ == "__main__":
    unittest.main()
