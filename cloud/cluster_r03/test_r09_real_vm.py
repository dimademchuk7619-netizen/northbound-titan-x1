"""Opt-in real guest execution test using QEMU software emulation."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM") == "1", "opt-in QEMU integration")
class RealVMTest(unittest.TestCase):
    def test_guest_executes(self):
        qemu = shutil.which("qemu-system-x86_64")
        self.assertIsNotNone(qemu, "QEMU required")
        # Original 16-bit guest writes a sentinel to debug port and exits.
        guest = bytes.fromhex("ba e9 00 b0 54 ee b0 49 ee b0 54 ee b0 41 ee b0 4e ee ba f4 00 b0 10 ee f4")
        with tempfile.TemporaryDirectory() as d:
            disk = Path(d) / "boot.img"
            disk.write_bytes(guest.ljust(510, b"\x00") + b"\x55\xaa")
            result = subprocess.run([qemu, "-accel", "tcg", "-m", "64",
                "-display", "none", "-serial", "none", "-monitor", "none",
                "-nic", "none", "-boot", "order=c", "-no-reboot", "-debugcon", "stdio",
                "-device", "isa-debug-exit,iobase=0xf4,iosize=0x04",
                "-drive", f"file={disk},format=raw,if=ide"],
                capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 33, result.stderr)
            self.assertIn(b"TITAN", result.stdout)
