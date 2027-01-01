import multiprocessing as mp
from pathlib import Path
import socket
import os
import signal
from renderer import Renderer
import time
from unittest.mock import patch
from resources import available, next_rows
import subprocess
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from dispatch import dispatch, save, HTTPServer, HOST, Worker, HTTPConnection, ENGINE


class Slow(Worker):
    def do_GET(self):
        time.sleep(.25)
        super().do_GET()


class LowMemory(Worker):
    def do_GET(self):
        with patch("resources.available", return_value=1):
            super().do_GET()


class Corrupt(Worker):
    def send_header(self, key, value):
        super().send_header(key, "wrong" if key == "X-SHA256" else value)


def serve(pipe, handler):
    with HTTPServer((HOST, 0), handler) as server:
        pipe.send(server.server_port)
        pipe.close()
        server.serve_forever()


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.engine = Renderer(ENGINE)
        self.addCleanup(self.engine.close)

    def verify(self, band):
        expected = subprocess.check_output([ENGINE, *map(str, band)], timeout=20)
        self.assertEqual(self.engine.render(band, len(expected)), expected)

    def test_reuse_and_resize(self):
        for band in ((360, 0, 0, 1), (1080, 1, 540, 720), (720, 0, 610, 700),
                     (360, 1, 0, 1), (360, 0, 0, 1)):
            self.verify(band)
        self.assertEqual(self.engine.starts, 1)

    def test_external_exit(self):
        self.engine.start()
        self.engine.process.kill()
        self.engine.process.wait(timeout=3)
        self.verify((360, 0, 80, 120))
        self.assertEqual(self.engine.starts, 2)

    def test_stalled_engine(self):
        self.engine.start()
        child = self.engine.process
        os.kill(child.pid, signal.SIGSTOP)
        os.waitpid(child.pid, os.WUNTRACED)
        self.engine.timeout = .15
        with self.assertRaises(TimeoutError):
            self.engine.render((360, 1, 0, 1), 1920)
        self.assertIsNotNone(child.poll())
        self.assertIsNone(self.engine.channel)
        self.engine.timeout = 20
        self.verify((360, 1, 0, 1))

    def test_invalid_stream(self):
        with self.assertRaises((EOFError, ConnectionError)):
            self.engine.render((720, 1, 0, 181), 10)
        self.assertIsNone(self.engine.process)
        self.verify((720, 1, 0, 1))

    def test_server_cleanup(self):
        with HTTPServer((HOST, 0), Worker) as srv:
            srv.renderer.start()
            child = srv.renderer.process
        self.assertIsNotNone(child.poll())
        srv.server_close()


class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = mp.get_context("spawn")
        cls.ports = []
        for handler in (Worker, Worker, Worker, Corrupt, Slow, LowMemory):
            reader, writer = ctx.Pipe(False)
            process = ctx.Process(target=serve, args=(writer, handler))
            process.start()
            writer.close()
            cls.addClassCleanup(process.join, 5)
            cls.addClassCleanup(process.terminate)
            if not reader.poll(10):
                raise RuntimeError("Worker startup timeout")
            cls.ports.append(reader.recv())
            reader.close()

        cls.low = cls.ports.pop()
        cls.slow = cls.ports.pop()

    def reference(self, h, v):
        engine = ENGINE.parents[1] / "r02_hotfix01/ray"
        return subprocess.check_output([engine, str(h), str(v)], timeout=45)

    def test_all_frames(self):
        for h in (360, 720, 1080):
            for v in (0, 1):
                data, counts, errors = dispatch(self.ports[:3], h, v, 83)
                self.assertFalse(errors)
                self.assertEqual(sum(counts.values()), (h+82)//83)
                self.assertEqual(data, self.reference(h, v))
                print(h, v, counts, flush=True)

    def test_failover(self):
        with socket.socket() as offline:
            offline.bind((HOST, 0))
            dead = offline.getsockname()[1]
            bad = self.ports[-1]
            data, counts, errors = dispatch([dead, bad, self.ports[0]], 360, 1, 90)
            self.assertEqual(set(errors), {dead, bad})
            self.assertEqual(counts[self.ports[0]], 4)
            self.assertEqual(data, self.reference(360, 1))
            with self.assertRaises(RuntimeError):
                dispatch([dead, bad], 360, 0)

    def test_invalid(self):
        for path, code in [("/ray1/360/0/0/181", 400), ("/ray1/720/0/719/721", 400),
                           ("/ray1/360/0/5/5", 400), ("/unknown", 404)]:
            conn = HTTPConnection(HOST, self.ports[0], timeout=5)
            conn.request("GET", path)
            self.assertEqual(conn.getresponse().status, code)
            conn.close()
        with self.assertRaises(ValueError):
            dispatch(self.ports[:1]*2, 360, 0)
        self.assertEqual(subprocess.run([ENGINE, "360", "0", "-1", "3"]).returncode, 2)

    def test_auto(self):
        for h in (360, 720, 1080):
            for v in (0, 1):
                report = {}
                data, counts, errors = dispatch(self.ports[:3], h, v, rows=None, report=report)
                self.assertFalse(errors)
                self.assertEqual(data, self.reference(h, v))
                stats = report["workers"]
                self.assertEqual(sum(s["rows"] for s in stats.values()), h)
                for port, s in stats.items():
                    self.assertGreater(s["rate"], 0)
                    self.assertEqual(len(s["bands"]), counts[port])
                    self.assertEqual(sum(s["bands"]), s["rows"])

    def test_slow(self):
        report = {}
        data, _, errors = dispatch([self.ports[0], self.slow], 720, 1, rows=None, report=report)
        self.assertFalse(errors)
        self.assertEqual(data, self.reference(720, 1))
        stats = report["workers"]
        print("delay test", stats, flush=True)
        self.assertGreater(stats[self.ports[0]]["rows"], stats[self.slow]["rows"])

    def test_low_worker(self):
        data, _, errors = dispatch([self.low, self.ports[0]], 360, 0, rows=None)
        self.assertIn("503", errors[self.low])
        self.assertEqual(data, self.reference(360, 0))

    def test_low_dispatcher(self):
        for amount in (None, 1024):
            with patch("resources.available", return_value=amount), patch("dispatch.fetch") as job:
                with self.assertRaises(MemoryError):
                    dispatch(self.ports[:1], 1080, 1)
                job.assert_not_called()

    def test_group_limit(self):
        with TemporaryDirectory() as directory:
            p = Path(directory)
            (p/"self").mkdir()
            (p/"meminfo").write_text("MemAvailable: 8192 kB")
            (p/"self/cgroup").write_text("0::/child")
            (p/"child").mkdir()
            (p/"memory.max").write_text("10000")
            (p/"memory.current").write_text("7000")
            (p/"child/memory.max").write_text("max")
            self.assertEqual(available(p, p), 3000)
            (p/"child/memory.max").write_text("900")
            (p/"child/memory.current").write_text("950")
            self.assertEqual(available(p, p), 0)

    def test_policy(self):
        self.assertGreater(next_rows(2000, 800, 3), next_rows(200, 800, 3))
        self.assertEqual(next_rows(10000, 800, 2), 180)
        self.assertEqual(next_rows(10000, 7, 3), 7)

    def test_bounds_and_coverage(self):
        for workers in range(1, 17):
            for rate in (None, 0, 20, 600, 1200, 100000):
                for left in range(1, 1081):
                    n = next_rows(rate, left, workers)
                    self.assertTrue(1 <= n <= min(left, 180))
                    if workers <= 6 and left >= 60:
                        self.assertGreaterEqual(n, 60)
                        self.assertTrue(left == n or left-n >= 60)

    def test_costly_tail(self):
        for rate in (0, 200, 500, 1000, 5000):
            left = 1080
            jobs = []
            while left:
                rows = next_rows(rate, left, 3)
                jobs.append(rows)
                left -= rows
            self.assertLessEqual(len(jobs), 18)
            self.assertEqual(sum(jobs), 1080)

    def test_auto_retry(self):
        data, _, errors = dispatch([self.ports[-1], self.ports[0]], 720, 1, None)
        self.assertIn(self.ports[-1], errors)
        self.assertEqual(data, self.reference(720, 1))

    def test_save(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "preview.png"
            data, _, _ = dispatch(self.ports[:2], 360, 0)
            save(path, 360, data)
            with self.assertRaises(FileExistsError):
                save(path, 360, bytes(len(data)))
            with Image.open(path) as image:
                self.assertEqual(image.tobytes(), data)
            self.assertEqual(list(path.parent.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
