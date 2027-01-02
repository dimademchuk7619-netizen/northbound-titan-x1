import tempfile
import unittest
from virtual_storage import plan, inspect

class VirtualStorageTests(unittest.TestCase):
    def test_exact_fit(self):
        self.assertTrue(plan(80, 100, 10, 10)["fits"])

    def test_shortfall(self):
        result = plan(81, 100, 10, 10)
        self.assertEqual(result["shortfall_bytes"], 1)
        self.assertFalse(result["allocated"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            plan(True, 100)
        with self.assertRaises(ValueError):
            plan(1, -1)

    def test_probe(self):
        with tempfile.TemporaryDirectory() as path:
            result = inspect(path, 1)
            self.assertGreater(result["total_bytes"], 0)
            self.assertFalse(result["physical_ssd_verified"])
