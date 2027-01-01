"""Measure full loopback HTTP reads of warm frames with compute slot held."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from statistics import median
from threading import Thread
from time import perf_counter
from server import HTTPServer, Handler

with HTTPServer(("127.0.0.1", 0), Handler) as service:
    service.warm()
    thread = Thread(target=service.serve_forever)
    thread.start()

    def request(i):
        view = i % 2
        start = perf_counter()
        conn = HTTPConnection(*service.server_address, timeout=5)
        try:
            conn.request("GET", f"/frame/1080/{view}")
            resp = conn.getresponse()
            data = resp.read()
            if (resp.status != 200 or resp.getheader("X-Frame-Cache") != "HIT"
                    or data != service.cache[1080, view]):
                raise RuntimeError("Bad response")
            return (perf_counter()-start)*1000
        finally:
            conn.close()

    try:
        with service.job, ThreadPoolExecutor(6) as pool:
            times = sorted(pool.map(request, range(60)))
        print(len(times), "median", median(times), "P95", times[56], "max", times[-1])
    finally:
        service.shutdown()
        thread.join()
