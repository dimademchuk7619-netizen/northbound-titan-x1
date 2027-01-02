"""Bounded local calibration; includes process startup overhead."""
import json
from statistics import median
from distributed import compute
from node_agent import discover

def calibrate(n=1000000,repeats=3,runner=compute,cpu=None):
    if type(repeats) is not int or not 1<=repeats<=5:
        raise ValueError("Invalid repeats")
    cpu=discover()["cpu"] if cpu is None else cpu
    if type(cpu) is not int or cpu<1:
        raise ValueError("Invalid CPU count")
    candidates=[w for w in (1,2,4,8) if w<=cpu and w<=n]
    if not candidates:
        raise ValueError("No candidates")
    samples={w:[] for w in candidates}
    for i in range(repeats):
        for w in (candidates if i%2==0 else candidates[::-1]):
            result=runner(n,w)
            if result["value"]!=n*(n+1)*(2*n+1)//6:
                raise RuntimeError("Incorrect result")
            samples[w].append(result["elapsed_seconds"])
    medians={w:median(v) for w,v in samples.items()}
    best=min(candidates,key=lambda w:(medians[w],w))
    return {"cpu":cpu,"n":n,"samples":samples,"median_seconds":medians,"selected":best}

if __name__=="__main__":
    print(json.dumps(calibrate(),indent=2))
