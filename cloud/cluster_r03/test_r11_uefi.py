import os
import json
import socket
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM") == "1", "opt-in QEMU integration")
class UefiBootTest(unittest.TestCase):
    def test_uefi_firmware(self):
        self.boot(False)

    def test_uefi_with_tpm2(self):
        self.boot(True)

    def test_secure_boot_firmware(self):
        self.boot(True, secure=True)

    def test_system_disk(self):
        self.boot(True, secure=True, disk=True)

    def test_install_media_attachment(self):
        self.boot(True, secure=True, disk=True, media=True)

    @unittest.skipUnless(os.environ.get("TITAN_WINDOWS_ISO"), "requires externally supplied official Windows ISO")
    def test_windows_install_media(self):
        iso=Path(os.environ["TITAN_WINDOWS_ISO"]).resolve(strict=True)
        self.assertTrue(iso.is_file())
        self.assertGreater(iso.stat().st_size, 1024**3)
        expected=os.environ.get("TITAN_WINDOWS_ISO_SHA256","").lower()
        self.assertRegex(expected,r"^[0-9a-f]{64}$")
        import hashlib
        with iso.open("rb") as source:
            self.assertEqual(hashlib.file_digest(source,"sha256").hexdigest(),expected)
        self.boot(True, secure=True, disk=True, media=True, windows_iso=iso)

    def boot(self, tpm, secure=False, disk=False, media=False, windows_iso=None):
        firmware = Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
        variables = Path("/usr/share/OVMF/OVMF_VARS_4M.fd")
        if secure:
            firmware = Path("/usr/share/OVMF/OVMF_CODE_4M.secboot.fd")
            variables = Path("/usr/share/OVMF/OVMF_VARS_4M.ms.fd")
        self.assertTrue(firmware.is_file())
        self.assertTrue(variables.is_file())
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            nvram = root / "vars.fd"
            shutil.copyfile(variables, nvram)
            serial = root / "serial.log"
            extra=["-global","driver=cfi.pflash01,property=secure,value=on"] if secure else []
            if tpm:
                state=root / "tpm"
                state.mkdir()
                endpoint=root / "tpm.sock"
                subprocess.run(["swtpm","socket","--tpm2","--tpmstate",f"dir={state}","--ctrl",f"type=unixio,path={endpoint}","--daemon","--terminate"],check=True,timeout=10)
                extra+=["-chardev",f"socket,id=chrtpm,path={endpoint}","-tpmdev","emulator,id=tpm0,chardev=chrtpm","-device","tpm-tis,tpmdev=tpm0"]
            if disk:
                image=root / "system.qcow2"
                subprocess.run(["qemu-img","create","-f","qcow2",str(image),"64G"],check=True,timeout=15)
                info=json.loads(subprocess.check_output(["qemu-img","info","--output=json",str(image)],timeout=15))
                self.assertEqual(info["virtual-size"],64*1024**3)
                self.assertLess(image.stat().st_size,16*1024**2)
                extra+=["-drive",f"file={image},format=qcow2,if=ide,id=systemdisk"]
            if media:
                iso=windows_iso or root / "test-media.iso"
                if windows_iso is None:
                    iso.write_bytes(bytes(2048*32))
                extra+=["-drive",f"file={iso},format=raw,media=cdrom,if=ide,readonly=on,id=installmedia","-boot","order=d"]
            qmp=root / "qmp.sock"
            p = subprocess.Popen(["qemu-system-x86_64","-machine","q35,smm=on" if secure else "q35","-accel","tcg","-m","4096" if windows_iso else "512","-smp","2" if windows_iso else "1",
                "-display","none","-monitor","none","-nic","none",
                "-drive",f"if=pflash,format=raw,readonly=on,file={firmware}",
                "-drive",f"if=pflash,format=raw,file={nvram}",
                "-serial",f"file:{serial}","-qmp",f"unix:{qmp},server=on,wait=off"]+extra,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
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
                if tpm:
                    with socket.socket(socket.AF_UNIX) as s:
                        s.settimeout(5)
                        s.connect(str(qmp))
                        with s.makefile("rwb") as stream:
                            json.loads(stream.readline())
                            def cmd(name):
                                stream.write(json.dumps({"execute":name}).encode()+b"\n")
                                stream.flush()
                                while True:
                                    reply=json.loads(stream.readline())
                                    if "error" in reply: raise RuntimeError(reply)
                                    if "return" in reply: return reply["return"]
                            cmd("qmp_capabilities")
                            if disk:
                                blocks=cmd("query-block")
                                self.assertTrue(any(x.get("inserted",{}).get("image",{}).get("virtual-size")==64*1024**3 for x in blocks))
                            if media:
                                self.assertTrue(any(x.get("device")=="installmedia" and x.get("inserted",{}).get("ro") is True for x in blocks))
                            devices=cmd("query-tpm")
                            self.assertTrue(any(x["id"]=="tpm0" and x["model"]=="tpm-tis" for x in devices))
            finally:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
