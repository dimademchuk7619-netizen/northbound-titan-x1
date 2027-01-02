import socket
import struct
import unittest
from concurrent.futures import ThreadPoolExecutor
from test_r05_protocol import encode, MAX_BYTES
from test_r05_auth import Authenticator, sign


def read_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise EOFError("truncated frame")
        data.extend(chunk)
    return bytes(data)


def receive(sock, auth):
    sock.settimeout(2)
    size, seq = struct.unpack("!IQ", read_exact(sock, 12))
    if not 0 < size <= MAX_BYTES:
        raise ValueError("invalid frame size")
    tag = read_exact(sock, 32)
    raw = read_exact(sock, size)
    return auth.verify(seq, raw, tag)


class TransportTests(unittest.TestCase):
    def exchange(self, packet):
        key = b"x"*32
        auth = Authenticator({"a": key})
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            listener.settimeout(2)
            def server():
                conn, _ = listener.accept()
                with conn:
                    return receive(conn, auth)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(server)
                with socket.create_connection(listener.getsockname(), timeout=2) as client:
                    client.sendall(packet)
                    client.shutdown(socket.SHUT_WR)
                return future.result(timeout=3)

    def test_authenticated_tcp(self):
        raw = encode("a")
        packet = struct.pack("!IQ", len(raw), 1) + sign(b"x"*32, 1, raw) + raw
        self.assertTrue(self.exchange(packet))

    def test_oversized_frame(self):
        with self.assertRaises(ValueError):
            self.exchange(struct.pack("!IQ", MAX_BYTES+1, 1))

    def test_truncated_frame(self):
        with self.assertRaises(EOFError):
            self.exchange(struct.pack("!IQ", 10, 1) + b"x")
