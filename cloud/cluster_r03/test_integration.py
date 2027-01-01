import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from auth import Verifier
from gateway import Gateway
from registry import Registry
from scheduler import Scheduler
from lifecycle import Lifecycle
from transport import make_server,server_context,client_context,send

class IntegrationTests(unittest.TestCase):
    def test_two_nodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert,key=Path(tmp)/"cert.pem",Path(tmp)/"key.pem"
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=localhost","-addext","subjectAltName=DNS:localhost","-keyout",str(key),"-out",str(cert)],check=True,capture_output=True)
            now=[100]
            clock=lambda:now[0]
            registry=Registry(clock=clock)
            keys={"a":b"a"*32,"b":b"b"*32}
            server=make_server(Gateway(registry,Verifier(keys,clock=clock)),server_context(cert,key))
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                ctx=client_context(cert)
                def transmit(m,s):
                    return send(server.server_port,ctx,m,s)
                a=Lifecycle("a",keys["a"],lambda:{"cpu":4,"ram_mib":4096,"gpu_mib":0},transmit,clock)
                b=Lifecycle("b",keys["b"],lambda:{"cpu":8,"ram_mib":8192,"gpu_mib":0},transmit,clock)
                self.assertEqual(a.tick(),10)
                self.assertEqual(b.tick(),10)
                scheduler=Scheduler(registry)
                lease=scheduler.reserve(6,6144)
                self.assertEqual(lease.node_id,"b")
                self.assertIsNone(scheduler.reserve(6,6144))
                self.assertTrue(scheduler.release(lease.token))
                now[0]+=20
                self.assertEqual(a.tick(),10)
                now[0]+=10
                self.assertEqual([w.node_id for w in registry.snapshot()],["a"])
                self.assertIsNone(scheduler.reserve(6,6144))
                self.assertEqual(b.tick(),1)
                self.assertEqual(b.tick(),10)
                self.assertEqual(scheduler.reserve(6,6144).node_id,"b")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)
if __name__=="__main__":
    unittest.main()
