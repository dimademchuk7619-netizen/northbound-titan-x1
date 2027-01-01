import unittest
from desktop_sessions import DesktopSessions

class DesktopTests(unittest.TestCase):
    def test_capacity(self):
        s = DesktopSessions(1)
        a = s.create("alice")
        self.assertFalse(a["desktop_running"])
        with self.assertRaises(RuntimeError):
            s.create("bob")
        s.close("alice", a["id"])
        self.assertEqual(s.count(), 0)
        s.create("bob")

    def test_owner(self):
        s = DesktopSessions()
        a = s.create("alice")
        with self.assertRaises(PermissionError):
            s.close("bob", a["id"])
        with self.assertRaises(RuntimeError):
            s.create("alice")
        self.assertEqual(s.count(), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            DesktopSessions(0)
        with self.assertRaises(ValueError):
            DesktopSessions().create("")
