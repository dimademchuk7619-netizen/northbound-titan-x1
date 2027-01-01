import unittest
from supervisor import Supervisor

class Component:
    def __init__(self,fail=False):
        self.fail=fail
        self.stopped=False
    def tick(self):
        if self.fail:
            raise RuntimeError("test failure")
    def stop(self):
        self.stopped=True

class SupervisorTests(unittest.TestCase):
    def test_restart(self):
        now=[0]
        components=[Component(True),Component()]
        s=Supervisor(lambda:components.pop(0),lambda:now[0])
        self.assertEqual(s.tick(),"BACKOFF")
        self.assertEqual(s.tick(),"BACKOFF")
        now[0]=1
        self.assertEqual(s.tick(),"RUNNING")
        c=s.component
        s.stop()
        self.assertTrue(c.stopped)
        self.assertEqual(s.tick(),"STOPPED")
    def test_breaker(self):
        now=[0]
        s=Supervisor(lambda:Component(True),lambda:now[0])
        for i in range(5):
            s.tick()
            now[0]+=30
        self.assertEqual(s.state,"FAILED")
        self.assertEqual(s.tick(),"FAILED")
    def test_factory_failure(self):
        def factory():
            raise OSError("test")
        s=Supervisor(factory,lambda:0)
        self.assertEqual(s.tick(),"BACKOFF")
