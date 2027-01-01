"""One resident child per serial HTTP server. No cached pixels."""
import socket
import subprocess
from time import monotonic


class Renderer:
    def __init__(self, path, timeout=20):
        self.path = path
        self.timeout = timeout
        self.process = self.channel = None
        self.starts = 0

    def close(self):
        if self.channel is not None:
            self.channel.close()
            self.channel = None
        if self.process is not None:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait()
            self.process = None

    def start(self):
        self.close()
        self.channel, peer = socket.socketpair()
        with peer:
            self.process = subprocess.Popen([self.path, "--stream"], stdin=peer, stdout=peer)
        self.starts += 1

    def render(self, band, expected):
        try:
            if self.process is None or self.process.poll() is not None:
                self.start()
            deadline = monotonic()+self.timeout
            self.channel.settimeout(self.timeout)
            self.channel.sendall((" ".join(map(str, band))+"\n").encode("ascii"))
            data = bytearray(expected)
            remaining = memoryview(data)
            while remaining:
                seconds = deadline-monotonic()
                if seconds <= 0:
                    raise TimeoutError("Tile deadline")
                self.channel.settimeout(seconds)
                n = self.channel.recv_into(remaining)
                if not n:
                    raise EOFError("Renderer stopped during a band")
                remaining = remaining[n:]
            return data
        except BaseException:
            # Never reuse a partially consumed response on the next job.
            self.close()
            raise
