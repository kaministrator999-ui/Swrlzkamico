"""Synthetic tests for owner-initiated invitation policy."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from forge_connection_invites import Invitations, TTL, PER_OWNER
from forge_connection_policy import Denied
from test_forge_connection_policy import OWNER, OTHER, P1, P2

class InvitationTests(unittest.TestCase):
    def setUp(self):
        self.t=1000
        self.invites=Invitations(lambda:self.t)

    def qa(self,projects=None):
        return self.invites.create(OWNER,kind="chromium",projects=[] if projects is None else projects,scopes=["qa.view"])

    def test_owner_authority_and_one_use(self):
        created=self.qa([P1])
        self.assertEqual(self.invites.list(OTHER),[])
        listed=self.invites.list(OWNER)
        self.assertEqual(listed[0]["projects"],[P1])
        self.assertNotIn(created["invitationCode"],repr(listed))
        self.assertNotIn(created["invitationCode"],repr(self.invites._rows))
        with self.assertRaises(Denied):
            self.invites.cancel(OTHER,created["invitationId"])
        with self.assertRaises(Denied):
            self.invites.consume(created["invitationCode"],"codex")
        row=self.invites.consume(created["invitationCode"],"chromium")
        self.assertEqual(row["owner"],OWNER.hex)
        self.assertEqual(row["projects"],[P1])
        self.assertEqual(row["scopes"],["qa.view"])
        self.assertFalse(row["persistent"])
        with self.assertRaises(Denied):
            self.invites.consume(created["invitationCode"],"chromium")
        self.assertEqual(self.invites.list(OWNER),[])

    def test_expire_cancel_and_capacity(self):
        created=self.qa()
        self.invites.cancel(OWNER,created["invitationId"])
        with self.assertRaises(Denied):
            self.invites.consume(created["invitationCode"],"chromium")
        rows=[self.qa() for _ in range(PER_OWNER)]
        with self.assertRaises(Denied):self.qa()
        self.t+=TTL
        for row in rows:
            with self.assertRaises(Denied):
                self.invites.consume(row["invitationCode"],"chromium")
        self.assertEqual(self.invites.list(OWNER),[])
        self.qa()

    def test_persistent_scope_fixed_at_creation(self):
        a=self.invites.create(OWNER,kind="codex",projects=[P1,P2],scopes=["project.read"],persistent=True)
        row=self.invites.consume(a["invitationCode"],"codex")
        self.assertTrue(row["persistent"])
        self.assertEqual(row["projects"],[P1,P2])
        self.assertEqual(row["scopes"],["project.read"])
        for scopes,persistent in ((["qa.view"],True),(["qa.view","project.write"],False),(["project.read"],False)):
            with self.assertRaises(Denied):
                self.invites.create(OWNER,kind="chromium",projects=[],scopes=scopes,persistent=persistent)
        with self.assertRaises(Denied):
            self.invites.create(OWNER,kind="codex",projects=[],scopes=["project.read"],persistent=True)

    def test_concurrent_redemption(self):
        a=self.qa()
        def attempt(_):
            try:return self.invites.consume(a["invitationCode"],"chromium")
            except Denied:return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            replies=list(pool.map(attempt,range(8)))
        self.assertEqual(sum(r is not None for r in replies),1)

if __name__=="__main__":unittest.main()
