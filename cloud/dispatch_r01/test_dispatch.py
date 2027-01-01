import multiprocessing as mp
from pathlib import Path
import socket
import subprocess
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from dispatch import dispatch, save, HTTPServer, HOST, Worker, HTTPConnection, ENGINE


class Corrupt(Worker):
    def send_header(self, key, value):
        super().send_header(key, "wrong" if key == "X-SHA256" else value)


def serve(pipe, handler):
    with HTTPServer((HOST, 0), handler) as server:
        pipe.send(server.server_port)
        pipe.close()
        server.serve_forever()


class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = mp.get_context("spawn")
        cls.ports = []
        for handler in (Worker, Worker, Worker, Corrupt):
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
            data, counts, errors = dispatch([dead, bad, self.ports[0]], 360, 1)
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
