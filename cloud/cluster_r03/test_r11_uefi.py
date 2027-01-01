import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM") == "1", "opt-in QEMU integration")
class UefiBootTest(unittest.TestCase):
    def test_uefi_firmware(self):
        firmware = Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
        variables = Path("/usr/share/OVMF/OVMF_VARS_4M.fd")
        self.assertTrue(firmware.is_file())
        self.assertTrue(variables.is_file())
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            nvram = root / "vars.fd"
            shutil.copyfile(variables, nvram)
            serial = root / "serial.log"
            p = subprocess.Popen(["qemu-system-x86_64","-machine","q35","-accel","tcg","-m","512",
                "-display","none","-monitor","none","-nic","none",
                "-drive",f"if=pflash,format=raw,readonly=on,file={firmware}",
                "-drive",f"if=pflash,format=raw,file={nvram}",
                "-serial",f"file:{serial}"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    self.assertIsNone(p.poll(),"QEMU exited early")
                    data=serial.read_bytes() if serial.exists() else b""
                    if b"BdsDxe" in data or b"UEFI Interactive Shell" in data:
                        break
                    time.sleep(.25)
                else:
                    self.fail("No UEFI boot marker on serial console")
            finally:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
