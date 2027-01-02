import unittest
from concurrent.futures import ThreadPoolExecutor
from registry import Registry
from scheduler import Scheduler

class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.r=Registry()
        self.r.register("cpu",8,8192)
        self.r.register("gpu",8,8192,4096)
        self.s=Scheduler(self.r)
    def test_gpu(self):
        self.assertEqual(self.s.reserve(1,1024,4096).node_id,"gpu")
        self.assertIsNone(self.s.reserve(1,1024,1))
    def test_no_pooling(self):
        self.assertIsNone(self.s.reserve(16,8192))
    def test_release(self):
        lease=self.s.reserve(8,8192)
        self.assertEqual(lease.node_id,"cpu")
        self.assertTrue(self.s.release(lease.token))
        self.assertFalse(self.s.release(lease.token))
        self.assertEqual(self.s.reserve(8,8192).node_id,"cpu")
    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=16) as pool:
            leases=list(pool.map(lambda _:self.s.reserve(1,1024),range(40)))
        self.assertEqual(sum(v is not None for v in leases),16)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.s.reserve(True,1024)
if __name__=="__main__":
    unittest.main()
