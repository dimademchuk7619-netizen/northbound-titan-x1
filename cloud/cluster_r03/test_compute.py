import unittest
from registry import Registry
from scheduler import Scheduler
from jobs import Jobs
from compute import run_local,sum_squares

class ComputeTests(unittest.TestCase):
    def setUp(self):
        registry=Registry()
        registry.register("local",1,1024,0)
        self.jobs=Jobs(Scheduler(registry))
    def test_compute(self):
        job=self.jobs.submit(1,1024)
        result=run_local(self.jobs,self.jobs.schedule(),1000000)
        self.assertEqual(result.value,333333833333500000)
        self.assertGreaterEqual(result.elapsed_seconds,0)
        self.assertEqual(self.jobs.get(job.id).state,"SUCCEEDED")
        self.jobs.submit(1,1024)
        self.assertIsNotNone(self.jobs.schedule())
    def test_failure(self):
        job=self.jobs.submit(1,1024)
        with self.assertRaises(ValueError):
            run_local(self.jobs,self.jobs.schedule(),1000001)
        self.assertEqual(self.jobs.get(job.id).state,"FAILED")
        self.jobs.submit(1,1024)
        self.assertIsNotNone(self.jobs.schedule())
    def test_bounds(self):
        for n in (0,-1,True,1000001):
            with self.assertRaises(ValueError):
                sum_squares(n)
if __name__=="__main__":
    unittest.main()
