"""Deployment-inert patch tests with synthetic source and no live credentials."""
import ast
import sys
import types
import unittest
from unittest.mock import patch
from cutover_ovh_station import patch_store, patch_station, METHODS, AUTHORITY, ORIGIN

class CutoverPatchTests(unittest.TestCase):
    def test_replace_only_six_public_functions(self):
        legacy = "def _config():\n    return 'legacy'\n\n"
        source=legacy+"\n".join("def "+name+"("+args+"):\n    return 'old'\n" for name,args in METHODS.items())
        candidate=patch_store(source)
        self.assertIn(legacy.strip(),candidate)
        self.assertEqual(len([n for n in ast.parse(candidate).body if isinstance(n,ast.FunctionDef)]),7)
        adapter=types.ModuleType("station_account_adapter")
        for name in METHODS:
            setattr(adapter,name,lambda *args,n=name:(n,args))
        namespace={}
        with patch.dict(sys.modules,{"station_account_adapter":adapter}):
            exec(compile(candidate,"<synthetic>","exec"),namespace)
            self.assertEqual(namespace["_config"](),"legacy")
            self.assertEqual(namespace["configured"](),("configured",()))
            self.assertEqual(namespace["save_chat"]("owner",{},2),("save_chat",("owner",{},2)))

    def test_exact_origin_guard_precedes_original_body(self):
        source='''def account_status():
    return {"authority":"encrypted-upstash-google-account-chat"}
async def account_google(request):
    return original_google(request)
def account_logout(request):
    return original_logout(request)
'''
        candidate=patch_station(source)
        tree=ast.parse(candidate)
        funcs={n.name:n for n in tree.body}
        self.assertIn(AUTHORITY,candidate)
        self.assertNotIn("encrypted-upstash-google-account-chat",candidate)
        self.assertEqual(candidate.count(ORIGIN),2)
        self.assertIsInstance(funcs["account_google"].body[0],ast.If)
        self.assertIsInstance(funcs["account_google"].body[1],ast.If)
        self.assertIsInstance(funcs["account_logout"].body[0],ast.If)
        self.assertIn("original_google(request)",candidate)
        self.assertIn("original_logout(request)",candidate)

if __name__=="__main__":
    unittest.main()
