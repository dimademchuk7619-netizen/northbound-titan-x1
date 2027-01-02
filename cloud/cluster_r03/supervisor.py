"""Cooperative supervisor for trusted local components."""
from collections import deque
from time import monotonic

class Supervisor:
    def __init__(self,factory,clock=monotonic):
        self.factory=factory
        self.clock=clock
        self.component=None
        self.state="STOPPED"
        self.failures=0
        self.retry_at=0
        self.events=deque(maxlen=256)
        self.closed=False

    def _event(self,state):
        self.state=state
        self.events.append((self.clock(),state))

    def tick(self):
        if self.closed or self.state=="FAILED":
            return self.state
        if self.clock()<self.retry_at:
            return self.state
        try:
            if self.component is None:
                self.component=self.factory()
                self._event("STARTING")
            self.component.tick()
            self._event("RUNNING")
        except Exception:
            if self.component is not None:
                try:
                    self.component.stop()
                except Exception:
                    self._event("FAILED")
                    return self.state
                self.component=None
            self.failures+=1
            if self.failures>=5:
                self._event("FAILED")
            else:
                self.retry_at=self.clock()+min(30,2**(self.failures-1))
                self._event("BACKOFF")
        return self.state

    def stop(self):
        self.closed=True
        if self.component is not None:
            try:
                self.component.stop()
            except Exception:
                self._event("FAILED")
                raise
            self.component=None
        self._event("STOPPED")
