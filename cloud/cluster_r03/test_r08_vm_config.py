import unittest
from vm_config import TARGET, assess

class VMConfigTests(unittest.TestCase):
    def test_shortfall(self):
        result = assess(TARGET, {"vcpu": 4, "ram_mib": 15700})
        self.assertEqual(result["shortfall"]["vcpu"], 60)
        self.assertEqual(result["shortfall"]["ram_mib"], 246444)
        self.assertIsNone(result["shortfall"]["vram_mib"])
        self.assertFalse(result["capacity_sufficient"])

    def test_sufficient_is_not_boot(self):
        result = assess(TARGET, TARGET)
        self.assertTrue(result["capacity_sufficient"])
        self.assertFalse(result["vm_boot_verified"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            assess(dict(TARGET, vcpu=True), TARGET)
        with self.assertRaises(ValueError):
            assess(TARGET, dict(TARGET, ram_mib=-1))
