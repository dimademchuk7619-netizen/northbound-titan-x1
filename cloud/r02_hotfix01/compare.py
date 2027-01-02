"""Run from r02_hotfix01 after compiling both binaries."""
import importlib.util
from pathlib import Path
import statistics
import threading
import time
import server

path = Path(__file__).resolve().parents[1] / "r02/server.py"
spec = importlib.util.spec_from_file_location("baseline", path)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

for key in server.ROUTES.values():
    if old.render(*key) != server.render(*key):
        raise ValueError(f"PNG mismatch {key}")

for mod in (old, server):
    with mod.HTTPServer(("127.0.0.1", 0), mod.Handler) as s:
        s.frame((1080, 0))
        s.job.acquire()
        timer = threading.Timer(.6, s.job.release)
        timer.start()
        start = time.perf_counter()
        _, status = s.frame((1080, 0))
        print(mod.__name__, status, (time.perf_counter()-start)*1000, "ms")
        timer.join()

times = [[], []]
for i in range(12):
    for j in (i%2, 1-i%2):
        t = time.perf_counter()
        (old, server)[j].render(1080, (i//2)%2)
        times[j].append(round(1000*(time.perf_counter()-t), 2))
for series in times:
    print(series, "median", statistics.median(series), "max", max(series))
