"""Single-owner local CPU admission prototype."""
from threading import RLock
from smartpower import admit

class Admission:
    def __init__(self,jobs,telemetry):
        self.jobs=jobs
        self.telemetry=telemetry
        self.lock=RLock()
        self.active=None

    def next(self):
        with self.lock:
            if self.active is not None:
                if self.jobs.get(self.active.id).state=="RESERVED":
                    return None
                self.active=None
            load,free,capacity=self.telemetry()
            if not admit(load,free,1,1,capacity):
                return None
            self.active=self.jobs.schedule(lambda job: not job.gpu_mib and admit(load,free,job.ram_mib,job.cpu,capacity))
            return self.active

    def poll(self):
        return self.next()
