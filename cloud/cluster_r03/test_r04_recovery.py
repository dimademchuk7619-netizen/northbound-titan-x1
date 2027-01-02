import unittest
from test_r04_scheduler import Scheduler


class RecoverableScheduler(Scheduler):
    def remove_node(self, node):
        """Remove node and return lost reservations for caller-managed retry."""
        with self.lock:
            if node not in self.nodes:
                return []
            del self.nodes[node]
            lost = [(job, cpu, ram) for job, (n, cpu, ram)
                    in self.jobs.items() if n == node]
            for job, _, _ in lost:
                del self.jobs[job]
            return lost


class RecoveryTests(unittest.TestCase):
    def test_node_loss_and_retry(self):
        s = RecoverableScheduler()
        s.register("a", 2, 1024)
        s.register("b", 2, 1024)
        self.assertEqual(s.assign("job", 2, 1024), "a")
        lost = s.remove_node("a")
        self.assertEqual(lost, [("job", 2, 1024)])
        self.assertEqual(s.remove_node("a"), [])
        self.assertEqual(s.assign(*lost[0]), "b")

    def test_unavailable_capacity(self):
        s = RecoverableScheduler()
        s.register("a", 2, 1024)
        s.register("b", 1, 512)
        s.assign("job", 2, 1024)
        lost = s.remove_node("a")
        self.assertIsNone(s.assign(*lost[0]))
        self.assertEqual(s.jobs, {})

    def test_other_reservations_preserved(self):
        s = RecoverableScheduler()
        s.register("a", 1, 512)
        s.register("b", 1, 512)
        s.assign("one", 1, 512)
        s.assign("two", 1, 512)
        s.remove_node("a")
        self.assertEqual(s.jobs, {"two": ("b", 1, 512)})
