import unittest
from policy import next_rows

class PolicyTests(unittest.TestCase):
    def test_bounds(self):
        for remaining in range(1,1081):
            for workers in range(1,17):
                for rate in (None, 1, 100, 1000, 100000):
                    n = next_rows(rate, remaining, workers)
                    self.assertTrue(1 <= n <= min(180, remaining))
                    self.assertLessEqual(n, (remaining+workers-1)//workers)
    def test_invalid(self):
        for args in [(None,0,1),(None,1,0),(float("nan"),1,1),(0,1,1)]:
            with self.assertRaises(ValueError):
                next_rows(*args)
    def test_speed(self):
        self.assertGreater(next_rows(2000,1080,3),next_rows(500,1080,3))

if __name__ == "__main__":
    unittest.main()
