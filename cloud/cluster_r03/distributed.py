"""Local multi-process prototype, not a remote cluster."""
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

def partition(n,workers):
    if type(n) is not int or not 1<=n<=1000000:
        raise ValueError("Invalid size")
    if type(workers) is not int or not 1<=workers<=8:
        raise ValueError("Invalid worker count")
    workers=min(n,workers)
    return [(1+i*n//workers,1+(i+1)*n//workers) for i in range(workers)]

def partial(bounds):
    a,b=bounds
    return sum(i*i for i in range(a,b))

def compute(n,workers=2):
    parts=partition(n,workers)
    start=perf_counter()
    with ProcessPoolExecutor(max_workers=len(parts)) as pool:
        values=list(pool.map(partial,parts))
    total=sum(values)
    if total!=n*(n+1)*(2*n+1)//6:
        raise RuntimeError("Reduction mismatch")
    return {"value":total,"partitions":len(parts),"elapsed_seconds":perf_counter()-start}
