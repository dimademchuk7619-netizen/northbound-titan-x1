"""Balanced 1080p comparison, same binary and scheduler in both arms."""
from contextlib import ExitStack
from threading import Thread
from statistics import median
import subprocess
import json
from time import perf_counter
from dispatch import HTTPServer, Worker, HOST, ENGINE, dispatch


def compare():
    refs = [subprocess.check_output([ENGINE.parents[1]/"r02_hotfix01/ray", "1080", str(v)],
                                    timeout=45) for v in range(2)]
    with ExitStack() as stack:
        servers = {}
        for mode in ("oneshot", "resident"):
            servers[mode] = []
            for _ in range(3):
                srv = stack.enter_context(HTTPServer((HOST, 0), Worker, oneshot=mode=="oneshot"))
                thread = Thread(target=srv.serve_forever, args=(.05,))
                thread.start()
                stack.callback(thread.join)
                stack.callback(srv.shutdown)
                servers[mode].append(srv)

        def sample(mode, view, rows):
            ports = [srv.server_port for srv in servers[mode]]
            start = perf_counter()
            data, counts, errors = dispatch(ports, 1080, view, rows)
            elapsed = round(1000*(perf_counter()-start), 3)
            if errors or data != refs[view]:
                raise RuntimeError(f"Bad frame {mode} {errors}")
            return {"ms": elapsed, "requests": sum(counts.values())}

        for mode in servers:
            sample(mode, 0, 90)
        runs = []
        for i in range(12):
            for rows in ((90, None) if i%2 == 0 else (None, 90)):
                view = (i//2)%2
                order = list(servers)
                if (i%2 == 0) == (rows == 90):
                    order.reverse()
                runs.append({"rows": rows, "view": view,
                             "samples": {m: sample(m, view, rows) for m in order}})
        stats = {}
        for rows in (90, None):
            for mode in servers:
                samples = [r["samples"][mode] for r in runs if r["rows"] == rows]
                times = [s["ms"] for s in samples]
                stats[f"{rows or 'auto'}-{mode}"] = dict(median_ms=median(times),
                    max_ms=max(times), requests=sum(s["requests"] for s in samples))
        starts = [s.renderer.starts for s in servers["resident"]]
        print(json.dumps(dict(summary=stats, starts_including_warmup=starts, runs=runs)))


if __name__ == "__main__":
    compare()
