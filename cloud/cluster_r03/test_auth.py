import unittest
from concurrent.futures import ThreadPoolExecutor
from auth import sign,Verifier

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.key=b"x"*32
        self.v=Verifier({"node":self.key},clock=lambda:100)
        self.m={"node_id":"node","timestamp":100,"nonce":"a"*32,"payload":{"cpu":4}}
    def test_replay(self):
        sig=sign(self.key,self.m)
        self.assertTrue(self.v.verify(self.m,sig))
        self.assertFalse(self.v.verify(self.m,sig))
    def test_tamper(self):
        sig=sign(self.key,self.m)
        self.m["payload"]["cpu"]=64
        self.assertFalse(self.v.verify(self.m,sig))
    def test_stale(self):
        self.m["timestamp"]=69
        self.assertFalse(self.v.verify(self.m,sign(self.key,self.m)))
    def test_unknown(self):
        self.m["node_id"]="unknown"
        self.assertFalse(self.v.verify(self.m,sign(self.key,self.m)))
    def test_concurrent_replay(self):
        sig=sign(self.key,self.m)
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(lambda _:self.v.verify(self.m,sig),range(32))),1)
    def test_short_key(self):
        with self.assertRaises(ValueError):
            sign(b"short",self.m)
if __name__=="__main__":
    unittest.main()
