import unittest
from tuning_runtime import coder_arguments, vision_arguments

class RuntimeTests(unittest.TestCase):
    def test_replace(self):
        original = ["llama-server", "-t", "4", "--ctx-size=4096", "--port", "16947", "--mmap"]
        self.assertEqual(coder_arguments(original, {"threads": 8, "context": 2048, "mmap": False}),
                         ["llama-server", "--port", "16947", "--threads", "8", "--ctx-size", "2048", "--no-mmap"])
    def test_vision_batch(self):
        self.assertEqual(vision_arguments(["llama-server", "--port", "16948"], {"threads_batch": 8, "batch": 512, "ubatch": 256}),
                         ["llama-server", "--port", "16948", "--threads-batch", "8", "--batch-size", "512", "--ubatch-size", "256"])
    def test_invalid(self):
        for settings in ({"batch": 32, "ubatch": 64}, {"mlock": True, "swap_mib": 128}, {"threads_batch": 0}):
            with self.assertRaises(ValueError):
                coder_arguments(["llama-server"], settings)
    def test_malformed(self):
        with self.assertRaises(ValueError):
            coder_arguments(["llama-server", "--threads"], {"threads": 4})
    def test_reset_arguments(self):
        original = ["llama-server", "--threads", "4", "--mlock"]
        self.assertEqual(coder_arguments(original, {}), original)
        self.assertEqual(coder_arguments(original, {"mlock": False}), original[:-1])
