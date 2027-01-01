import os
import subprocess
import tempfile
import unittest
from pathlib import Path

@unittest.skipUnless(os.environ.get("TITAN_LINUX_KERNEL"), "opt-in Linux boot")
class LinuxBootTest(unittest.TestCase):
    def test_linux_userspace(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"init.c").write_text("#include <stdio.h>\n#include <unistd.h>\n#include <pthread.h>\n#include <stdint.h>\n#include <sys/reboot.h>\nstatic uint64_t sums[2];\nstatic void *work(void *arg){unsigned k=(unsigned)(uintptr_t)arg; for(uint64_t i=1+k*500000;i<=500000+k*500000;i++) sums[k]+=i*i; return NULL;}\nint main(void){pthread_t a,b; if(pthread_create(&a,NULL,work,(void*)0)||pthread_create(&b,NULL,work,(void*)1)) return 1; pthread_join(a,NULL); pthread_join(b,NULL); printf(\"TITAN_SUM=%llu\\n\",(unsigned long long)(sums[0]+sums[1])); puts(\"TITAN_LINUX_USERSPACE_OK\"); fflush(stdout); sync(); reboot(RB_POWER_OFF); return 0;}")
            subprocess.run(["gcc","-static","-pthread","-Os",str(root/"init.c"),"-o",str(root/"init")],check=True)
            with (root/"initrd").open("wb") as out:
                subprocess.run(["cpio","-o","-H","newc"],cwd=root,input=b"init\n",stdout=out,check=True)
            result=subprocess.run(["qemu-system-x86_64","-accel","tcg","-cpu","max","-m","512","-smp","2","-display","none","-serial","stdio","-monitor","none","-nic","none","-no-reboot","-kernel",os.environ["TITAN_LINUX_KERNEL"],"-initrd",str(root/"initrd"),"-append","console=ttyS0 rdinit=/init panic=1"],capture_output=True,timeout=90)
            self.assertIn(b"TITAN_LINUX_USERSPACE_OK",result.stdout)
            self.assertIn(b"TITAN_SUM=333333833333500000",result.stdout)
            self.assertEqual(result.returncode,0,result.stderr)
