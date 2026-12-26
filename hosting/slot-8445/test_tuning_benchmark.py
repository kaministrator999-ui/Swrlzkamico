import tempfile
import unittest
from pathlib import Path
from tuning_store import Store
from tuning_benchmark import run_coder, PROMPTS

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/"history.sqlite")
        self.ident=self.store.save("coder",{"threads":4})
    def test_repeatable(self):
        calls=[]
        def complete(body):
            calls.append(body)
            return {"timings":{"prompt_per_second":20,"predicted_per_second":5}}
        run_coder(self.store,self.ident,{},complete,lambda:self.ident)
        self.assertEqual([x["prompt"] for x in calls],list(PROMPTS))
        self.assertTrue(all(x["seed"]==42 and x["n_predict"]==128 for x in calls))
        row=self.store.history("coder")[0]
        self.assertEqual(row["metrics"]["generation_tokens_per_second"],5)
        self.assertEqual(row["config_id"],self.ident)
    def test_wrong_configuration(self):
        with self.assertRaises(ValueError):
            run_coder(self.store,self.ident,{},lambda x:self.fail("Unexpected inference"),lambda:"other")
        self.assertEqual(self.store.history("coder"),[])
    def test_failed_run(self):
        def complete(body):
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            run_coder(self.store,self.ident,{},complete,lambda:self.ident)
        self.assertEqual(self.store.history("coder")[0]["status"],"failed")
