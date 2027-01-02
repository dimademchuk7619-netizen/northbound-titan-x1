import unittest
from performance import calibrate

class PerformanceTests(unittest.TestCase):
    def test_selection(self):
        def runner(n,w):
            return {"value":n*(n+1)*(2*n+1)//6,"elapsed_seconds":{1:4,2:1,4:2}[w]}
        result=calibrate(100,3,runner,cpu=6)
        self.assertEqual(result["selected"],2)
        self.assertEqual(set(result["samples"]),{1,2,4})
    def test_real(self):
        result=calibrate(100000,2,cpu=2)
        self.assertIn(result["selected"],(1,2))
        self.assertEqual(len(result["samples"][1]),2)
    def test_bad_result(self):
        with self.assertRaises(RuntimeError):
            calibrate(100,1,lambda n,w:{"value":0,"elapsed_seconds":1},cpu=1)
if __name__=="__main__":
    unittest.main()
