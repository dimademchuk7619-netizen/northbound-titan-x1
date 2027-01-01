import os
import selectors
import time
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_LINUX_KERNEL"),"opt-in Linux boot")
class RemoteConsoleTest(unittest.TestCase):
    def test_remote_console(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ("bin","proc","sys","dev","tmp"):
                (root/name).mkdir()
            shutil.copy2(shutil.which("busybox"),root/"bin/busybox")
            (root/"bin/sh").symlink_to("busybox")
            init=root/"init"
            init.write_text("""#!/bin/sh
set -e
B=/bin/busybox
$B mount -t proc proc /proc
$B mount -t sysfs sysfs /sys
$B mount -t devtmpfs devtmpfs /dev
$B uname -s
$B mkdir /tmp/titan
printf 'TITAN_STORAGE_OK' > /tmp/titan/check
$B grep -qx TITAN_STORAGE_OK /tmp/titan/check
$B grep -q '^MemTotal:' /proc/meminfo
echo TITAN_CONSOLE_READY
IFS= read -r request < /dev/ttyS0
case "$request" in
  TITAN_QUERY) $B uname -s; echo TITAN_REPLY_OK ;;
  *) echo TITAN_BAD_REQUEST ;;
esac
$B sync
$B poweroff -f
""")
            init.chmod(0o755)
            names="\n".join(str(p.relative_to(root)) for p in sorted(root.rglob("*")))+"\n"
            with (root/"initrd").open("wb") as out:
                subprocess.run(["cpio","-o","-H","newc"],cwd=root,input=names.encode(),stdout=out,check=True)
            with subprocess.Popen(["qemu-system-x86_64","-accel","tcg","-cpu","max","-m","512","-smp","2","-display","none","-serial","stdio","-monitor","none","-nic","none","-no-reboot","-kernel",os.environ["TITAN_LINUX_KERNEL"],"-initrd",str(root/"initrd"),"-append","console=ttyS0 rdinit=/init panic=1"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
                output=bytearray()
                try:
                    with selectors.DefaultSelector() as sel:
                        sel.register(proc.stdout,selectors.EVENT_READ)
                        deadline=time.monotonic()+60
                        while b"TITAN_CONSOLE_READY" not in output:
                            remaining=deadline-time.monotonic()
                            if remaining<=0 or not sel.select(remaining):
                                self.fail("Guest readiness timeout: "+repr(output[-2000:]))
                            chunk=os.read(proc.stdout.fileno(),4096)
                            if not chunk:
                                self.fail("Guest exited before readiness")
                            output.extend(chunk)
                    tail,_=proc.communicate(input=b"TITAN_QUERY\n",timeout=30)
                    output.extend(tail)
                    result=subprocess.CompletedProcess(proc.args,proc.returncode,bytes(output),b"")
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
            self.assertIn(b"TITAN_REPLY_OK",result.stdout)
            self.assertIn(b"TITAN_CONSOLE_READY",result.stdout)
            self.assertEqual(result.returncode,0,result.stderr)
