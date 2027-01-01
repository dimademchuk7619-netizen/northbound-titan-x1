import hashlib
import hmac
import unittest
from threading import RLock
from test_r05_protocol import decode, encode


def sign(key, sequence, raw):
    if type(sequence) is not int or not 0 <= sequence < 2**64:
        raise ValueError("invalid sequence")
    return hmac.digest(key, b"TITAN-HB-v1\x00" + sequence.to_bytes(8, "big") + raw, "sha256")


class Authenticator:
    """In-memory authentication prototype; keys supplied by trusted caller."""
    def __init__(self, keys):
        if any(not isinstance(k, bytes) or len(k) < 32 for k in keys.values()):
            raise ValueError("keys must contain at least 32 bytes")
        self.keys = dict(keys)
        self.last = {}
        self.lock = RLock()

    def verify(self, sequence, raw, tag):
        msg = decode(raw)
        node = msg["node"]
        key = self.keys.get(node)
        if key is None or not isinstance(tag, bytes) or len(tag) != 32:
            return False
        expected = sign(key, sequence, raw)
        if not hmac.compare_digest(expected, tag):
            return False
        with self.lock:
            if sequence <= self.last.get(node, -1):
                return False
            self.last[node] = sequence
            return True


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.key = b"x"*32  # fixture only, never a deployment secret
        self.auth = Authenticator({"a": self.key})
        self.raw = encode("a")

    def test_replay_and_order(self):
        tag = sign(self.key, 2, self.raw)
        self.assertTrue(self.auth.verify(2, self.raw, tag))
        self.assertFalse(self.auth.verify(2, self.raw, tag))
        self.assertFalse(self.auth.verify(1, self.raw, sign(self.key, 1, self.raw)))
        self.assertTrue(self.auth.verify(3, self.raw, sign(self.key, 3, self.raw)))

    def test_wrong_key_and_unknown_node(self):
        self.assertFalse(self.auth.verify(1, self.raw, sign(b"y"*32, 1, self.raw)))
        raw = encode("b")
        self.assertFalse(self.auth.verify(1, raw, sign(self.key, 1, raw)))

    def test_sequence_tampering(self):
        self.assertFalse(self.auth.verify(2, self.raw, sign(self.key, 1, self.raw)))
        self.assertTrue(self.auth.verify(1, self.raw, sign(self.key, 1, self.raw)))
