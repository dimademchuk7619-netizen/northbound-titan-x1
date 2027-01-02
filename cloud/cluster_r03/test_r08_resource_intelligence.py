import unittest
from resource_intelligence import plan

class ResourceIntelligenceTests(unittest.TestCase):
    def test_memory_limit(self):
        self.assertEqual(plan(8, 1536, 512, 8, 0.2)["recommended_workers"], 2)

    def test_cpu_limit(self):
        self.assertEqual(plan(2, 8192, 512, 8, 0.2)["recommended_workers"], 2)

    def test_overload(self):
        self.assertFalse(plan(8, 8192, 512, 8, 0.85)["admitted"])

    def test_no_headroom(self):
        self.assertFalse(plan(8, 512, 1, 8, 0.1)["admitted"])

    def test_invalid(self):
        for load in (-1, 2, float("nan")):
            with self.assertRaises(ValueError):
                plan(8, 8192, 512, 8, load)
        with self.assertRaises(ValueError):
            plan(8, 8192, 0, 8, 0.2)
