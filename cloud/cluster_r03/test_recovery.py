import tempfile
import unittest
from pathlib import Path
from jobs import Job
from recovery import Recovery

class RecoveryTests(unittest.TestCase):
    def test_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"jobs.sqlite"
            store=Recovery(path)
            store.checkpoint(Job("a",1,1024,0))
            store.checkpoint(Job("b",2,2048,0,"RESERVED","lease","node"))
            store.checkpoint(Job("c",1,1024,0,"SUCCEEDED"))
            store.close()
            store=Recovery(path)
            try:
                a,b,c=store.restore()
                self.assertEqual(a["state"],"QUEUED")
                self.assertEqual(b["state"],"INTERRUPTED")
                self.assertIsNone(b["token"])
                self.assertEqual(c["state"],"SUCCEEDED")
            finally:
                store.close()
    def test_update(self):
        store=Recovery(":memory:")
        try:
            store.checkpoint(Job("a",1,1024,0))
            store.checkpoint(Job("a",1,1024,0,"CANCELLED"))
            self.assertEqual(len(store.restore()),1)
            self.assertEqual(store.restore()[0]["state"],"CANCELLED")
        finally:
            store.close()
