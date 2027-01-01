import unittest
from concurrent.futures import ThreadPoolExecutor
from desktop_sessions import DesktopSessions

class SessionLifecycleTest(unittest.TestCase):
    def test_concurrent_capacity_and_cleanup(self):
        sessions = DesktopSessions(limit=2)
        def request(i):
            owner = "client-" + str(i)
            try:
                return owner, sessions.create(owner)
            except RuntimeError:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            admitted = [x for x in pool.map(request, range(16)) if x]
        self.assertEqual(len(admitted), 2)
        self.assertEqual(sessions.count(), 2)
        owner, session = admitted[0]
        with self.assertRaises(PermissionError):
            sessions.close("other", session["id"])
        self.assertEqual(sessions.count(), 2)
        for owner, session in admitted:
            sessions.close(owner, session["id"])
        self.assertEqual(sessions.count(), 0)
        new = sessions.create("reconnected")
        self.assertFalse(new["desktop_running"])
        sessions.close("reconnected", new["id"])
        self.assertEqual(sessions.count(), 0)
