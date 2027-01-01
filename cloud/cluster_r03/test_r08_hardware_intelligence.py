import unittest
from hardware_intelligence import report

class HardwareIntelligenceTests(unittest.TestCase):
    def test_unknown_gpu_and_shortfall(self):
        result = report(resource_probe=lambda: {"cpu":4,"ram_mib":15700,"gpu_mib":0,"gpu_verified":False},
                        storage_probe=lambda p: {"plan":{"budget_bytes": 10*1024**3}},
                        vm_probe=lambda: {"vm_boot_verified":False})
        self.assertIsNone(result["capacity"]["vram_mib"])
        self.assertEqual(result["target_assessment"]["shortfall"]["vcpu"],60)
        self.assertFalse(result["gaming_ready_verified"])
        self.assertFalse(result["target_assessment"]["capacity_sufficient"])
