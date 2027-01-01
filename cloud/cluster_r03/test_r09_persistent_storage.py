import os
import subprocess
import tempfile
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM")=="1","opt-in QEMU")
class PersistentStorageTest(unittest.TestCase):
    def test_guest_disk_persistence(self):
        # BIOS disk I/O: write sector 2, then boot a separate reader.
        # Both guests use the same disposable raw floppy image.
        writer=bytes.fromhex("31 c0 8e d8 8e c0 bb 00 06 c7 07 54 49 b8 01 03 b9 02 00 30 f6 cd 13 72 0b ba f4 00 b0 10 ee fa f4 eb fd 90 90 ba f4 00 b0 11 ee f4")
        reader=bytes.fromhex("31 c0 8e d8 8e c0 bb 00 06 b8 01 02 b9 02 00 30 f6 cd 13 72 10 81 3f 54 49 75 0a ba f4 00 b0 10 ee fa f4 eb fd ba f4 00 b0 11 ee f4")
        with tempfile.TemporaryDirectory() as d:
            disk=Path(d)/"disk.img"
            def sector(code):
                return code.ljust(510,b"\x00")+b"\x55\xaa"
            disk.write_bytes(sector(writer)+bytes(1474560-512))
            def boot():
                result=subprocess.run(["qemu-system-x86_64","-accel","tcg","-m","64","-display","none","-serial","none","-monitor","none","-nic","none","-boot","order=a","-device","isa-debug-exit,iobase=0xf4,iosize=0x04","-drive",f"file={disk},format=raw,if=floppy"],capture_output=True,timeout=30)
                self.assertEqual(result.returncode,33,result.stderr)
            boot()
            self.assertEqual(disk.read_bytes()[512:514],b"TI")
            with disk.open("r+b") as f:
                f.write(sector(reader))
            boot()
