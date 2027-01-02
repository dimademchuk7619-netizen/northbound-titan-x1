import unittest
from registry import Registry
from scheduler import Scheduler
from jobs import Jobs

class JobTests(unittest.TestCase):
    def setUp(self):
        r=Registry()
        r.register("a",4,4096)
        self.jobs=Jobs(Scheduler(r))
    def test_queue(self):
        a=self.jobs.submit(4,4096)
        b=self.jobs.submit(4,4096)
        self.assertEqual(self.jobs.schedule().id,a.id)
        self.assertIsNone(self.jobs.schedule())
        self.assertEqual(self.jobs.finish(a.id,True).state,"SUCCEEDED")
        self.assertEqual(self.jobs.schedule().id,b.id)
        self.assertEqual(self.jobs.finish(b.id,False).state,"FAILED")
    def test_cancel(self):
        a=self.jobs.submit(4,4096)
        b=self.jobs.submit(4,4096)
        self.jobs.schedule()
        self.assertTrue(self.jobs.cancel(a.id))
        self.assertFalse(self.jobs.cancel(a.id))
        self.assertEqual(self.jobs.schedule().id,b.id)
    def test_skip_unfit(self):
        a=self.jobs.submit(8,8192)
        b=self.jobs.submit(1,1024)
        self.assertEqual(self.jobs.schedule().id,b.id)
        self.assertEqual(self.jobs.get(a.id).state,"QUEUED")
    def test_invalid_transition(self):
        a=self.jobs.submit(1,1024)
        with self.assertRaises(ValueError):
            self.jobs.finish(a.id,True)
    def test_invalid_request(self):
        with self.assertRaises(ValueError):
            self.jobs.submit(0,1024)
if __name__=="__main__":
    unittest.main()
