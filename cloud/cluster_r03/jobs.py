"""Local job state engine; no arbitrary command execution."""
from dataclasses import dataclass,replace
from threading import RLock
from uuid import uuid4

@dataclass(frozen=True)
class Job:
    id:str
    cpu:int
    ram_mib:int
    gpu_mib:int
    state:str="QUEUED"
    token:str|None=None
    node_id:str|None=None

class Jobs:
    def __init__(self,scheduler):
        self.scheduler=scheduler
        self._jobs={}
        self._lock=RLock()

    def submit(self,cpu,ram_mib,gpu_mib=0):
        for v,lo in ((cpu,1),(ram_mib,1),(gpu_mib,0)):
            if type(v) is not int or v<lo:
                raise ValueError("Invalid resource request")
        with self._lock:
            if len(self._jobs)>=4096:
                raise RuntimeError("Job store full")
            job=Job(uuid4().hex,cpu,ram_mib,gpu_mib)
            self._jobs[job.id]=job
            return job

    def get(self,id):
        with self._lock:
            return self._jobs[id]

    def schedule(self,eligible=None):
        with self._lock:
            for job in self._jobs.values():
                if job.state!="QUEUED" or (eligible is not None and not eligible(job)):
                    continue
                lease=self.scheduler.reserve(job.cpu,job.ram_mib,job.gpu_mib)
                if lease:
                    updated=replace(job,state="RESERVED",token=lease.token,node_id=lease.node_id)
                    self._jobs[job.id]=updated
                    return updated
            return None

    def finish(self,id,success):
        if type(success) is not bool:
            raise ValueError("Expected boolean")
        with self._lock:
            job=self._jobs[id]
            if job.state!="RESERVED":
                raise ValueError("Job not reserved")
            self.scheduler.release(job.token)
            updated=replace(job,state="SUCCEEDED" if success else "FAILED",token=None)
            self._jobs[id]=updated
            return updated

    def cancel(self,id):
        with self._lock:
            job=self._jobs[id]
            if job.state not in ("QUEUED","RESERVED"):
                return False
            if job.token:
                self.scheduler.release(job.token)
            self._jobs[id]=replace(job,state="CANCELLED",token=None)
            return True
