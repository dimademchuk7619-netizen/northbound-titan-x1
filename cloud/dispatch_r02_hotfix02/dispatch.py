"""Private loopback workers and a pull queue for RayCore horizontal bands."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer as BaseServer
from renderer import Renderer
from io import BytesIO
from pathlib import Path
from collections import deque
import json
from resources import admit, next_rows, MIB
import re
import subprocess
from tempfile import NamedTemporaryFile
from time import perf_counter

ENGINE = Path(__file__).with_name("tile").resolve()
HEIGHTS = (360, 720, 1080)
HOST = "127.0.0.1"


def size(h, v, start, end):
    if (h not in HEIGHTS or v not in (0, 1) or
            not 0 <= start < end <= h or end-start > 180):
        raise ValueError("Invalid band")
    return (end-start)*(h*16//9)*3


class HTTPServer(BaseServer):
    def __init__(self, address, handler, *, oneshot=False):
        self.renderer = None if oneshot else Renderer(ENGINE)
        super().__init__(address, handler)

    def server_close(self):
        if self.renderer is not None:
            self.renderer.close()
        super().server_close()


class Worker(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def do_GET(self):
        match = re.fullmatch(r"/ray1/([0-9]{3,4})/([01])/([0-9]{1,4})/([0-9]{1,4})", self.path)
        if not match:
            return self.send_error(404)
        try:
            expected = size(*map(int, match.groups()))
        except ValueError:
            return self.send_error(400)
        try:
            admit(16*MIB + expected*4)
        except MemoryError:
            return self.send_error(503, "Memory budget unavailable")
        try:
            engine = self.server.renderer
            if engine is None:
                data = subprocess.check_output([ENGINE, *match.groups()], timeout=20)
            else:
                data = engine.render(tuple(map(int, match.groups())), expected)
            if len(data) != expected:
                raise ValueError("Short render")
        except (OSError, EOFError, ValueError, subprocess.SubprocessError):
            return self.send_error(503)
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(expected))
        self.send_header("X-Band", self.path)
        self.send_header("X-SHA256", sha256(data).hexdigest())
        self.end_headers()
        self.wfile.write(data)


def fetch(port, band):
    expected = size(*band)
    path = "/ray1/" + "/".join(map(str, band))
    conn = HTTPConnection(HOST, port, timeout=25)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        if (resp.status != 200 or resp.getheader("X-Band") != path or
                resp.getheader("Content-Length") != str(expected)):
            raise ValueError(f"Bad band headers, status {resp.status}")
        data = resp.read(expected+1)
        if len(data) != expected or sha256(data).hexdigest() != resp.getheader("X-SHA256"):
            raise ValueError("Invalid band contents")
        return data
    finally:
        conn.close()


def timed_fetch(port, band):
    start = perf_counter()
    data = fetch(port, band)
    return data, max(perf_counter()-start, 1e-6)


def dispatch(ports, height, view, rows=90, report=None, *, policy=next_rows):
    if not 1 <= len(ports) <= 16 or len(set(ports)) != len(ports):
        raise ValueError("Choose 1 to 16 different workers")
    if any(not 1 <= port <= 65535 for port in ports) or (
            rows is not None and not 1 <= rows <= 180):
        raise ValueError("Bad port or band height")
    stride = size(height, view, 0, 1)
    free = admit(32*MIB + 6*stride*height)
    stats = {p: {"rows": 0, "ms": 0., "rate": None, "bands": []} for p in ports}
    counts = dict.fromkeys(ports, 0)
    errors, running = {}, {}
    ready, retry = deque(ports), deque()
    cursor = 0
    result = bytearray(height*stride)
    completed = bytearray(height)
    with ThreadPoolExecutor(len(ports)) as pool:
        while running or retry or cursor < height:
            while ready and (retry or cursor < height):
                port = ready.popleft()
                if retry:
                    band = retry.popleft()
                else:
                    n = rows or policy(stats[port]["rate"], height-cursor,
                                          len(ports)-len(errors))
                    band = height, view, cursor, min(height, cursor+n)
                    cursor = band[3]
                running[pool.submit(timed_fetch, port, band)] = port, band
            if not running:
                raise RuntimeError(f"No healthy worker left: {errors}")
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                port, band = running.pop(future)
                try:
                    data, seconds = future.result()
                except (OSError, HTTPException, ValueError) as err:
                    errors[port] = str(err)
                    retry.append(band)
                    continue
                _, _, start, end = band
                n = end-start
                if len(data) != n*stride or any(completed[start:end]):
                    raise RuntimeError("Bad band coverage")
                result[start*stride:end*stride] = data
                completed[start:end] = bytes([1])*n
                counts[port] += 1
                worker = stats[port]
                worker["rows"] += n
                worker["bands"].append(n)
                worker["ms"] += 1000*seconds
                prev = worker["rate"]
                worker["rate"] = n/seconds if prev is None else .6*prev + .4*n/seconds
                ready.append(port)
    if not all(completed):
        raise RuntimeError("Incomplete frame")
    if report is not None:
        report.update(available_bytes=free, workers=stats, errors=errors)
    return bytes(result), counts, errors


def save(path, height, rgb):
    from PIL import Image
    image = Image.frombytes("RGB", (height*16//9, height), rgb)
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=2)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_bytes(buffer.getvalue())
        path.hardlink_to(temp)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    worker = commands.add_parser("worker")
    worker.add_argument("port", type=int)
    worker.add_argument("--oneshot", action="store_true")
    frame = commands.add_parser("frame")
    frame.add_argument("output", type=Path)
    frame.add_argument("ports", nargs="+", type=int)
    frame.add_argument("--height", type=int, default=1080, choices=HEIGHTS)
    frame.add_argument("--view", type=int, default=0, choices=(0, 1))
    mode = frame.add_mutually_exclusive_group()
    mode.add_argument("--rows", type=int, choices=range(1,181), metavar="1..180", default=90)
    mode.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    if args.action == "worker":
        with HTTPServer((HOST, args.port), Worker, oneshot=args.oneshot) as server:
            server.serve_forever()
    else:
        start = perf_counter()
        report = {}
        data, counts, errors = dispatch(args.ports, args.height, args.view, None if args.auto else args.rows, report)
        save(args.output, args.height, data)
        report["seconds"] = perf_counter()-start
        print(json.dumps(report))
