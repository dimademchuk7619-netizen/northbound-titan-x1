import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from auth import sign,Verifier
from gateway import Gateway
from registry import Registry
from transport import make_server,server_context,client_context,send

class TransportTests(unittest.TestCase):
    def test_tls(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert,key=Path(tmp)/"cert.pem",Path(tmp)/"key.pem"
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=localhost","-addext","subjectAltName=DNS:localhost","-keyout",str(key),"-out",str(cert)],check=True,capture_output=True)
            secret=b"x"*32
            registry=Registry()
            server=make_server(Gateway(registry,Verifier({"a":secret})),server_context(cert,key))
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                port=server.server_port
                m={"node_id":"a","timestamp":int(time.time()),"nonce":"a"*32,"payload":{"op":"register","cpu":4,"ram_mib":8192,"gpu_mib":0}}
                sig=sign(secret,m)
                with self.assertRaises(ssl.SSLCertVerificationError):
                    send(port,ssl.create_default_context(),m,sig)
                self.assertEqual(send(port,client_context(cert),m,sig)[0],200)
                self.assertEqual(registry.snapshot()[0].cpu,4)
                self.assertEqual(send(port,client_context(cert),m,sig)[0],403)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)
if __name__=="__main__":
    unittest.main()
