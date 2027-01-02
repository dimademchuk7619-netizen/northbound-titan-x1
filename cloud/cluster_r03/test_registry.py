import unittest
from registry import Registry

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.r=Registry(clock=lambda:self.now)
    def test_expiry(self):
        self.r.register("a",4,8192)
        self.r.register("b",8,16384)
        self.now=20
        self.r.heartbeat("b")
        self.now=30
        self.assertEqual([w.node_id for w in self.r.snapshot()],["b"])
        with self.assertRaises(KeyError):
            self.r.heartbeat("a")
    def test_update(self):
        self.r.register("a",4,8192)
        self.r.register("a",8,16384)
        self.assertEqual(len(self.r.snapshot()),1)
        self.assertEqual(self.r.snapshot()[0].cpu,8)
    def test_invalid(self):
        for args in [("bad id",4,8192),("a",0,8192),("a",4,-1),("a",True,8192),("a",4,8192,-1)]:
            with self.assertRaises(ValueError):
                self.r.register(*args)
    def test_capacity(self):
        for i in range(1024):
            self.r.register(str(i),1,1024)
        with self.assertRaises(RuntimeError):
            self.r.register("extra",1,1024)
if __name__=="__main__":
    unittest.main()
