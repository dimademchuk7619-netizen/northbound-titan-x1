"""Balanced crossover. Same R02 protocol, engine and workers for all policies."""
from itertools import permutations
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import subprocess
import sys
import time
from dispatch import dispatch

root = Path(__file__).resolve().parents[1]
legacy = run_path(str(root / "dispatch_r02/resources.py"))["next_rows"]
modes = {"fixed": {"rows": 90}, "R02": {"rows": None, "policy": legacy},
         "hotfix": {"rows": None}}


def run(ports):
    refs = [subprocess.check_output([root / "r02_hotfix01/ray", "1080", str(v)],
                                    timeout=45) for v in range(2)]
    def measure(mode, view):
        t = time.perf_counter()
        data, counts, errors = dispatch(ports, 1080, view, **modes[mode])
        ms = round(1000*(time.perf_counter()-t), 3)
        if errors or data != refs[view]:
            raise RuntimeError(f"Invalid frame: {mode}, {view}, {errors}")
        return {"mode": mode, "ms": ms, "requests": sum(counts.values())}

    for name in modes:
        measure(name, 0)
    results = []
    for i, order in enumerate(permutations(modes)):
        for view in (i % 2, 1-i % 2):
            results.append({"view": view, "samples": [measure(m, view) for m in order]})
    summary = {}
    for mode in modes:
        samples = [s for row in results for s in row["samples"] if s["mode"] == mode]
        summary[mode] = {key: median(s[key] for s in samples) for key in ("ms", "requests")}
    print(json.dumps({"median": summary, "runs": results}))


if __name__ == "__main__":
    run(list(map(int, sys.argv[1:])))
