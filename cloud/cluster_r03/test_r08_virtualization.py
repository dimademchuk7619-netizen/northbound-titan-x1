import tempfile
import unittest
from pathlib import Path
from virtualization import probe

class VirtualizationTests(unittest.TestCase):
    def test_cpu_flag(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cpu = root / "cpuinfo"
            cpu.write_text("flags : sse vmx\n")
            result = probe(cpu, root / "missing")
            self.assertTrue(result["cpu_virtualization_flag"])
            self.assertFalse(result["kvm_character_device"])
            self.assertFalse(result["vm_boot_verified"])

    def test_regular_file_not_kvm(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            device = root / "kvm"
            device.touch()
            result = probe(root / "missing", device)
            self.assertFalse(result["kvm_access_hint"])
            self.assertFalse(result["gpu_passthrough_verified"])
