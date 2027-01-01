"""Private loopback workers and a pull queue for RayCore horizontal bands."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
from pathlib import Path
from queue import Empty, Queue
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
            data = subprocess.check_output([ENGINE, *match.groups()], timeout=20)
            if len(data) != expected:
                raise ValueError("Short render")
        except (OSError, ValueError, subprocess.SubprocessError):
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


def dispatch(ports, height, view, rows=90):
    if not 1 <= len(ports) <= 16 or len(set(ports)) != len(ports):
        raise ValueError("Choose 1 to 16 different workers")
    if any(not 1 <= port <= 65535 for port in ports) or not 1 <= rows <= 180:
        raise ValueError("Bad port or band height")
    size(height, view, 0, 1)
    pending = Queue()
    starts = list(range(0, height, rows))
    for y in starts:
        pending.put((height, view, y, min(height, y+rows)))

    def consume(port):
        completed = {}
        while True:
            try:
                band = pending.get_nowait()
            except Empty:
                return port, completed, None
            try:
                completed[band[2]] = fetch(port, band)
            except (OSError, HTTPException, ValueError) as err:
                pending.put(band)
                return port, completed, str(err)

    parts, errors = {}, {}
    counts = dict.fromkeys(ports, 0)
    with ThreadPoolExecutor(len(ports)) as pool:
        while not pending.empty():
            active = [p for p in ports if p not in errors]
            if not active:
                raise RuntimeError(f"No healthy worker left: {errors}")
            # A late failure can requeue work after healthy workers went idle.
            for port, done, error in pool.map(consume, active):
                counts[port] += len(done)
                parts.update(done)
                if error is not None:
                    errors[port] = error
    if set(parts) != set(starts):
        raise RuntimeError("Incomplete frame")
    return b"".join(parts[y] for y in starts), counts, errors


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
    frame = commands.add_parser("frame")
    frame.add_argument("output", type=Path)
    frame.add_argument("ports", nargs="+", type=int)
    frame.add_argument("--height", type=int, default=1080, choices=HEIGHTS)
    frame.add_argument("--view", type=int, default=0, choices=(0, 1))
    args = parser.parse_args()
    if args.action == "worker":
        with HTTPServer((HOST, args.port), Worker) as server:
            server.serve_forever()
    else:
        start = perf_counter()
        data, counts, errors = dispatch(args.ports, args.height, args.view)
        save(args.output, args.height, data)
        print("seconds", perf_counter()-start, "bands", counts, "errors", errors)
