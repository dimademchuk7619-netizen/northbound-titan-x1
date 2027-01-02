import unittest
from auth import sign,Verifier
from registry import Registry
from gateway import Gateway

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.now=100
        self.key=b"x"*32
        self.r=Registry(clock=lambda:self.now)
        self.g=Gateway(self.r,Verifier({"a":self.key},clock=lambda:self.now))
        self.i=0
    def send(self,payload,key=None):
        self.i+=1
        m={"node_id":"a","timestamp":self.now,"nonce":format(self.i,"032x"),"payload":payload}
        return self.g.handle(m,sign(key or self.key,m))
    def register(self):
        return self.send({"op":"register","cpu":4,"ram_mib":8192,"gpu_mib":0})
    def test_lifecycle(self):
        self.assertTrue(self.register()["ok"])
        self.now+=20
        self.assertTrue(self.send({"op":"heartbeat"})["ok"])
        self.now+=20
        self.assertEqual(len(self.r.snapshot()),1)
        self.now+=10
        self.assertEqual(len(self.r.snapshot()),0)
    def test_bad_key(self):
        self.assertFalse(self.send({"op":"register","cpu":4,"ram_mib":8192,"gpu_mib":0},b"y"*32)["ok"])
        self.assertEqual(self.r.snapshot(),())
    def test_invalid_operation(self):
        self.assertFalse(self.send({"op":"unknown"})["ok"])
        self.assertFalse(self.send({"op":"heartbeat","node_id":"b"})["ok"])
    def test_unknown_heartbeat(self):
        self.assertFalse(self.send({"op":"heartbeat"})["ok"])
if __name__=="__main__":
    unittest.main()
