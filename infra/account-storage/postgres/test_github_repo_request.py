import unittest
from types import SimpleNamespace
from github_repo_request import targets,explicit,answer
from fastapi import HTTPException

class RepoTargetTests(unittest.TestCase):
    def test_target_and_path(self):
        self.assertEqual(targets("Read README.md in repo owner/alpha"),["owner/alpha"])
        self.assertEqual(targets("Inspect https://github.com/owner/beta"),["owner/beta"])
        self.assertFalse(explicit("read src/index.js"))
        self.assertFalse(explicit("open a file"))
    def test_two_repos_and_no_default_mutation(self):
        record={"repo":"owner/default","token":"synthetic"}
        calls=[]
        def check(r,repo,op):
            calls.append((repo,op));return {"allowed":True,"repository":repo,"defaultBranch":"main"}
        g=SimpleNamespace(_config=lambda:{},_load=lambda c,u:record,_repo_name=lambda r:r,_effective_access=check,_github_repo_stats=lambda r,repo,b,s:repo,_read_repository_by_name=lambda r,repo,b,h:repo+":"+h)
        result,_=answer(g,"google:synthetic","Inspect repo owner/alpha and repo owner/beta")
        self.assertEqual(calls,[("owner/alpha","read"),("owner/beta","read")])
        self.assertEqual(record["repo"],"owner/default")
        self.assertIn("owner/beta",result)
        result,_=answer(g,"google:synthetic","Read README.md in repo owner/alpha")
        self.assertIn("owner/alpha:README.md",result)
        result,_=answer(g,"google:synthetic","Delete file in repo owner/alpha")
        self.assertIn("No repository was modified",result)
        self.assertEqual(len(calls),3)
    def test_denial_never_falls_back(self):
        def denied(*a):raise HTTPException(404,"not found")
        g=SimpleNamespace(_config=lambda:{},_load=lambda c,u:{"repo":"owner/default"},_repo_name=lambda r:r,_effective_access=denied)
        result,_=answer(g,"google:synthetic","Inspect repo owner/denied")
        self.assertIn("No fallback repository",result)
