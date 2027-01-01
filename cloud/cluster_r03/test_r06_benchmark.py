import hashlib
import json
import statistics
import time
import unittest
from test_r06_render import render


def benchmark(width=640,height=360,repeats=3):
    results=[]
    reference=None
    for workers in (1,2,4):
        durations=[]
        for _ in range(repeats):
            start=time.perf_counter()
            rgb=render(width,height,workers)
            durations.append(time.perf_counter()-start)
            digest=hashlib.sha256(rgb).hexdigest()
            if reference is None:
                reference=digest
            if digest!=reference:
                raise RuntimeError("render output mismatch")
        results.append({"workers":workers,"median_seconds":statistics.median(durations),
                        "samples_seconds":durations,"sha256":reference})
    baseline=results[0]["median_seconds"]
    for row in results:
        row["speedup"]=baseline/row["median_seconds"]
    return {"width":width,"height":height,"results":results}


class BenchmarkTests(unittest.TestCase):
    def test_measured_benchmark(self):
        report=benchmark()
        self.assertEqual(len(report["results"]),3)
        self.assertEqual(len({r["sha256"] for r in report["results"]}),1)
        self.assertTrue(all(r["median_seconds"]>0 for r in report["results"]))
        print("TITAN_RENDER_BENCHMARK="+json.dumps(report,sort_keys=True),flush=True)


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2))
