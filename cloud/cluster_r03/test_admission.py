import unittest
from concurrent.futures import ThreadPoolExecutor
from registry import Registry
from scheduler import Scheduler
from jobs import Jobs
from admission import Admission

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        r=Registry()
        r.register("local",4,8192,0)
        self.jobs=Jobs(Scheduler(r))
        self.telemetry=(.2,2048,4)
        self.a=Admission(self.jobs,lambda:self.telemetry)
    def test_skip(self):
        large=self.jobs.submit(4,4096)
        small=self.jobs.submit(1,1024)
        self.assertEqual(self.a.next().id,small.id)
        self.assertEqual(self.jobs.get(large.id).state,"QUEUED")
        self.assertIsNone(self.a.poll())
        self.jobs.finish(small.id,True)
        self.telemetry=(.2,8192,4)
        self.assertEqual(self.a.poll().id,large.id)
    def test_overload(self):
        j=self.jobs.submit(1,1024)
        self.telemetry=(.9,8192,4)
        self.assertIsNone(self.a.next())
        self.assertEqual(self.jobs.get(j.id).state,"QUEUED")
    def test_concurrent(self):
        self.jobs.submit(1,1024)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(lambda _:self.a.poll(),range(16)))
        self.assertEqual(sum(r is not None for r in results),1)
