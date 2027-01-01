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
                return None
            load,free,capacity=self.telemetry()
            if not admit(load,free,1,1,capacity):
                return None
            job=self.jobs.schedule()
            if job is None:
                return None
            if job.gpu_mib or not admit(load,free,job.ram_mib,job.cpu,capacity):
                # Existing Job Engine has no requeue operation. Keep reservation
                # pending rather than silently cancelling the job.
                self.active=job
                return None
            self.active=job
            return job

    def poll(self):
        with self.lock:
            if self.active is None:
                return self.next()
            job=self.jobs.get(self.active.id)
            if job.state!="RESERVED":
                self.active=None
                return None
            load,free,capacity=self.telemetry()
            if not job.gpu_mib and admit(load,free,job.ram_mib,job.cpu,capacity):
                return job
            return None
