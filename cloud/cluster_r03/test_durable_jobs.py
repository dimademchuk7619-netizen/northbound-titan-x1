import tempfile
import unittest
from pathlib import Path
from registry import Registry
from scheduler import Scheduler
from jobs import Jobs
from recovery import Recovery

class DurableTests(unittest.TestCase):
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"jobs.sqlite"
            r=Registry()
            r.register("local",4,4096,0)
            store=Recovery(path)
            jobs=Jobs(Scheduler(r),store)
            a=jobs.submit(1,1024)
            b=jobs.submit(1,1024)
            c=jobs.submit(1,1024)
            jobs.schedule()
            jobs.finish(a.id,True)
            jobs.schedule()
            store.close()
            store=Recovery(path)
            try:
                jobs=Jobs(Scheduler(r),store)
                self.assertEqual(jobs.get(a.id).state,"SUCCEEDED")
                self.assertEqual(jobs.get(b.id).state,"INTERRUPTED")
                self.assertEqual(jobs.schedule().id,c.id)
                jobs.cancel(c.id)
                self.assertEqual(store.restore()[2]["state"],"CANCELLED")
            finally:
                store.close()
    def test_failed_checkpoint(self):
        class Broken:
            def restore(self): return []
            def checkpoint(self,job):
                if job.state=="RESERVED": raise OSError("disk failure")
        r=Registry()
        r.register("local",1,1024,0)
        s=Scheduler(r)
        jobs=Jobs(s,Broken())
        j=jobs.submit(1,1024)
        with self.assertRaises(OSError):
            jobs.schedule()
        self.assertEqual(jobs.get(j.id).state,"QUEUED")
        self.assertIsNotNone(s.reserve(1,1024))
