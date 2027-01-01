import unittest
from concurrent.futures import ThreadPoolExecutor
from test_r04_scheduler import Scheduler


class ConcurrentSchedulerTests(unittest.TestCase):
    def test_parallel_admission(self):
        s = Scheduler()
        s.register("a", 8, 1024)
        s.register("b", 8, 1024)
        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(lambda i: s.assign(str(i), 1, 128), range(128)))
        self.assertEqual(results.count("a"), 8)
        self.assertEqual(results.count("b"), 8)
        self.assertEqual(results.count(None), 112)
        with ThreadPoolExecutor(max_workers=16) as pool:
            released = list(pool.map(s.release, map(str, range(128))))
        self.assertEqual(sum(released), 16)
        self.assertEqual(s.jobs, {})
        self.assertEqual(s.assign("full", 8, 1024), "a")

    def test_duplicate_job_race(self):
        s = Scheduler()
        s.register("a", 8, 1024)
        def submit(_):
            try:
                return s.assign("same", 1, 128)
            except ValueError:
                return "duplicate"
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(submit, range(32)))
        self.assertEqual(results.count("a"), 1)
        self.assertEqual(results.count("duplicate"), 31)
