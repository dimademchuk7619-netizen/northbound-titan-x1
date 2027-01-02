import tempfile
import unittest
from pathlib import Path
from smartpower import cpu_sample,utilization,available_mib,admit

class SmartPowerTests(unittest.TestCase):
    def test_samples(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stat"
            p.write_text("cpu 10 0 10 80 0 0 0 0 0 0\n")
            a=cpu_sample(p)
            p.write_text("cpu 30 0 10 160 0 0 0 0 0 0\n")
            self.assertAlmostEqual(utilization(a,cpu_sample(p)),0.2)
            p.write_text("MemAvailable: 2097152 kB\n")
            self.assertEqual(available_mib(p),2048)
    def test_admission(self):
        self.assertTrue(admit(.4,2048,1024,2,4))
        self.assertFalse(admit(.85,2048,1024,2,4))
        self.assertFalse(admit(.4,1200,1024,2,4))
        self.assertFalse(admit(.4,2048,1024,8,4))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            utilization((100,80),(100,80))
        with self.assertRaises(ValueError):
            admit(float("nan"),2048,1024,2,4)
if __name__=="__main__":
    unittest.main()
