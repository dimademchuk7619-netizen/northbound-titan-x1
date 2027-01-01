import unittest
from lifecycle import Lifecycle

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.messages=[]
        self.fail=False
        def send(m,sig):
            self.messages.append(m)
            if self.fail:
                raise OSError("offline")
            return 200,{"ok":True}
        self.agent=Lifecycle("a",b"x"*32,lambda:{"cpu":4,"ram_mib":8192,"gpu_mib":0},send)
    def test_reconnect(self):
        self.assertEqual(self.agent.tick(),10)
        self.assertEqual(self.agent.tick(),10)
        self.fail=True
        self.assertEqual(self.agent.tick(),1)
        self.assertFalse(self.agent.online)
        self.fail=False
        self.assertEqual(self.agent.tick(),10)
        self.assertEqual([m["payload"]["op"] for m in self.messages],["register","heartbeat","heartbeat","register"])
        self.assertEqual(len({m["nonce"] for m in self.messages}),4)
    def test_backoff(self):
        self.fail=True
        self.assertEqual([self.agent.tick() for _ in range(8)],[1,2,4,8,16,30,30,30])
    def test_stop(self):
        self.agent.stop()
        self.assertIsNone(self.agent.tick())
        self.assertEqual(self.messages,[])
if __name__=="__main__":
    unittest.main()
