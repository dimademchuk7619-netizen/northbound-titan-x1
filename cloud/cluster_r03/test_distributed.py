import unittest
from distributed import partition,compute

class DistributedTests(unittest.TestCase):
    def test_coverage(self):
        for n in (1,7,100,101):
            for workers in range(1,9):
                parts=partition(n,workers)
                self.assertEqual([i for a,b in parts for i in range(a,b)],list(range(1,n+1)))
    def test_parallel(self):
        result=compute(1000000,2)
        self.assertEqual(result["value"],333333833333500000)
        self.assertEqual(result["partitions"],2)
        self.assertGreaterEqual(result["elapsed_seconds"],0)
    def test_invalid(self):
        for n,w in ((0,2),(100,0),(100,9),(1000001,2),(True,2)):
            with self.assertRaises(ValueError):
                partition(n,w)
if __name__=="__main__":
    unittest.main()
