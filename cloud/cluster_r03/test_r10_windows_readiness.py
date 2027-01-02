"""Host capability smoke test; does not boot or license Windows."""
import os
import shutil
import subprocess
import unittest

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM") == "1", "opt-in QEMU integration")
class WindowsReadinessTest(unittest.TestCase):
    def test_device_models(self):
        qemu = shutil.which("qemu-system-x86_64")
        self.assertIsNotNone(qemu)
        def output(*args):
            return subprocess.check_output([qemu,*args], stderr=subprocess.STDOUT, text=True, timeout=15)
        self.assertIn("q35", output("-machine","help"))
        devices = output("-device","help")
        self.assertIn("qemu-xhci", devices)
        self.assertIn("usb-tablet", devices)
        self.assertIn("tpm-tis", devices)
        self.assertIn("virtio-blk-pci", devices)
