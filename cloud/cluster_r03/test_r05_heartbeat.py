import math
import time
import unittest
from threading import RLock


class HeartbeatRegistry:
    """Local lease model, not a network listener."""
    def __init__(self, ttl=15, clock=time.monotonic):
        if not math.isfinite(ttl) or ttl <= 0:
            raise ValueError("invalid TTL")
        self.ttl = ttl
        self.clock = clock
        self.lock = RLock()
        self.deadlines = {}

    def register(self, node):
        with self.lock:
            if node in self.deadlines:
                raise ValueError("duplicate node")
            self.deadlines[node] = self.clock() + self.ttl

    def heartbeat(self, node):
        with self.lock:
            now = self.clock()
            if node not in self.deadlines or now >= self.deadlines[node]:
                return False
            self.deadlines[node] = now + self.ttl
            return True

    def expire(self):
        with self.lock:
            now = self.clock()
            expired = sorted(n for n, d in self.deadlines.items() if now >= d)
            for node in expired:
                del self.deadlines[node]
            return expired


class HeartbeatTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.r = HeartbeatRegistry(15, lambda: self.now)

    def test_renewal_and_boundary(self):
        self.r.register("a")
        self.r.register("b")
        self.now = 10
        self.assertTrue(self.r.heartbeat("a"))
        self.now = 15
        self.assertEqual(self.r.expire(), ["b"])
        self.now = 25
        self.assertEqual(self.r.expire(), ["a"])
        self.assertEqual(self.r.expire(), [])

    def test_unknown_and_late_heartbeat(self):
        self.assertFalse(self.r.heartbeat("unknown"))
        self.r.register("a")
        self.now = 15
        self.assertFalse(self.r.heartbeat("a"))
        self.assertEqual(self.r.expire(), ["a"])

    def test_duplicate_and_invalid_ttl(self):
        self.r.register("a")
        with self.assertRaises(ValueError):
            self.r.register("a")
        for ttl in (0, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                HeartbeatRegistry(ttl)
