import unittest
from supervisor import Supervisor


class Component:
    def __init__(self, fail_tick=False, fail_stop=False):
        self.fail_tick = fail_tick
        self.fail_stop = fail_stop
        self.ticks = 0

    def tick(self):
        self.ticks += 1
        if self.fail_tick:
            raise RuntimeError("tick failure")

    def stop(self):
        if self.fail_stop:
            raise RuntimeError("stop failure")


class SupervisorEdgeTests(unittest.TestCase):
    def test_stop_before_start(self):
        def factory():
            self.fail("closed supervisor must not start")
        s = Supervisor(factory, lambda: 0)
        s.stop()
        self.assertEqual(s.tick(), "STOPPED")

    def test_cleanup_failure_prevents_restart(self):
        c = Component(True, True)
        s = Supervisor(lambda: c, lambda: 0)
        self.assertEqual(s.tick(), "FAILED")
        self.assertEqual(s.tick(), "FAILED")
        self.assertEqual(c.ticks, 1)

    def test_shutdown_failure_is_terminal(self):
        c = Component(False, True)
        s = Supervisor(lambda: c, lambda: 0)
        self.assertEqual(s.tick(), "RUNNING")
        with self.assertRaises(RuntimeError):
            s.stop()
        self.assertEqual(s.tick(), "FAILED")
        self.assertEqual(c.ticks, 1)

    def test_backoff_boundaries(self):
        now = [0]
        attempts = []
        def factory():
            attempts.append(now[0])
            raise RuntimeError("unavailable")
        s = Supervisor(factory, lambda: now[0])
        for deadline in (1, 3, 7, 15):
            self.assertEqual(s.tick(), "BACKOFF")
            now[0] = deadline - 0.001
            self.assertEqual(s.tick(), "BACKOFF")
            now[0] = deadline
        self.assertEqual(s.tick(), "FAILED")
        self.assertEqual(attempts, [0, 1, 3, 7, 15])

    def test_event_history_bounded(self):
        s = Supervisor(Component, lambda: 0)
        for _ in range(300):
            self.assertEqual(s.tick(), "RUNNING")
        self.assertEqual(len(s.events), 256)
