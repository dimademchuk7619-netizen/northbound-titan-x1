"""Paired CPU benchmark; run after HOTFIX02 check.sh."""
import sys
from pathlib import Path
from contextlib import ExitStack
from threading import Thread
from statistics import median
from time import perf_counter
import subprocess
import json
import math
from policy import next_rows as candidate
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dispatch_r02_hotfix02"))
from dispatch import HTTPServer, Worker, HOST, ENGINE, dispatch
from resources import next_rows as baseline

def main():
    refs = [subprocess.check_output([ENGINE.parents[1]/"r02_hotfix01/ray","1080",str(v)],timeout=45) for v in range(2)]
    with ExitStack() as stack:
        ports = []
        for _ in range(3):
            srv = stack.enter_context(HTTPServer((HOST,0),Worker))
            thread = Thread(target=srv.serve_forever,args=(.05,))
            thread.start()
            stack.callback(thread.join)
            stack.callback(srv.shutdown)
            ports.append(srv.server_port)
        def sample(policy, view):
            start = perf_counter()
            data, counts, errors = dispatch(ports,1080,view,None,policy=policy)
            ms = (perf_counter()-start)*1000
            if errors or data != refs[view]:
                raise RuntimeError("Frame mismatch or worker error")
            return dict(ms=ms, requests=sum(counts.values()))
        policies = {"baseline":baseline,"candidate":candidate}
        for p in policies.values():
            sample(p,0)
        runs = {k:[] for k in policies}
        for i in range(12):
            order = list(policies)
            if i%2: order.reverse()
            for k in order:
                runs[k].append(sample(policies[k],(i//2)%2))
        summary = {}
        for k, samples in runs.items():
            times = sorted(s["ms"] for s in samples)
            summary[k] = dict(median_ms=median(times),p95_ms=times[math.ceil(.95*len(times))-1],max_ms=max(times),requests=sum(s["requests"] for s in samples))
        print(json.dumps(dict(summary=summary,runs=runs),indent=2))

if __name__ == "__main__":
    main()
