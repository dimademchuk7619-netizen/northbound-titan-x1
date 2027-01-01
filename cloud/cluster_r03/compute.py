"""Trusted local CPU workload; not a remote execution service."""
from dataclasses import dataclass
from time import perf_counter

@dataclass(frozen=True)
class Result:
    job_id:str
    value:int
    elapsed_seconds:float

def sum_squares(n):
    if type(n) is not int or not 1<=n<=1000000:
        raise ValueError("Invalid workload size")
    return sum(i*i for i in range(1,n+1))

def run_local(jobs,job,n):
    if job.state!="RESERVED" or jobs.get(job.id)!=job:
        raise ValueError("Job must be reserved")
    start=perf_counter()
    try:
        if job.gpu_mib:
            raise ValueError("GPU workload unsupported")
        value=sum_squares(n)
        if value!=n*(n+1)*(2*n+1)//6:
            raise RuntimeError("Result verification failed")
    except Exception:
        jobs.finish(job.id,False)
        raise
    jobs.finish(job.id,True)
    return Result(job.id,value,perf_counter()-start)
