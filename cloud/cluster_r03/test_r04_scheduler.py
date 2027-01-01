"""In-memory scheduling prototype; no remote execution or GPU claims."""
import unittest
from threading import RLock


class Scheduler:
    def __init__(self):
        self.nodes = {}
        self.jobs = {}
        self.lock = RLock()

    @staticmethod
    def validate(cpu, ram):
        if any(type(x) is not int or x <= 0 for x in (cpu, ram)):
            raise ValueError("positive integer resources required")

    def register(self, node, cpu, ram):
        self.validate(cpu, ram)
        with self.lock:
            if node in self.nodes:
                raise ValueError("duplicate node")
            self.nodes[node] = (cpu, ram)

    def assign(self, job, cpu, ram):
        self.validate(cpu, ram)
        with self.lock:
            if job in self.jobs:
                raise ValueError("duplicate job")
            for node, (total_cpu, total_ram) in sorted(self.nodes.items()):
                used = [(c, r) for n, c, r in self.jobs.values() if n == node]
                if total_cpu - sum(c for c, r in used) >= cpu and total_ram - sum(r for c, r in used) >= ram:
                    self.jobs[job] = (node, cpu, ram)
                    return node
            return None

    def release(self, job):
        with self.lock:
            return self.jobs.pop(job, None) is not None


class SchedulerTests(unittest.TestCase):
    def test_capacity_and_release(self):
        s = Scheduler()
        s.register("a", 2, 1024)
        s.register("b", 1, 512)
        self.assertEqual(s.assign("first", 2, 1024), "a")
        self.assertEqual(s.assign("second", 1, 512), "b")
        self.assertIsNone(s.assign("third", 1, 1))
        self.assertTrue(s.release("first"))
        self.assertFalse(s.release("first"))
        self.assertEqual(s.assign("third", 1, 1), "a")

    def test_ram_limit(self):
        s = Scheduler()
        s.register("a", 8, 512)
        self.assertIsNone(s.assign("large", 1, 513))

    def test_invalid_and_duplicate(self):
        s = Scheduler()
        s.register("a", 2, 512)
        with self.assertRaises(ValueError):
            s.register("a", 2, 512)
        with self.assertRaises(ValueError):
            s.assign("bad", True, 512)
        s.assign("job", 1, 128)
        with self.assertRaises(ValueError):
            s.assign("job", 1, 128)
