import json
import re
import unittest

MAX_BYTES = 4096


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def decode(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid frame size")
    try:
        msg = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid frame") from exc
    if not isinstance(msg, dict) or set(msg) != {"v", "type", "node"}:
        raise ValueError("invalid schema")
    if type(msg["v"]) is not int or msg["v"] != 1 or msg["type"] != "heartbeat":
        raise ValueError("unsupported message")
    if not isinstance(msg["node"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", msg["node"]):
        raise ValueError("invalid node")
    return msg


def encode(node):
    raw = json.dumps({"v": 1, "type": "heartbeat", "node": node}, separators=(",", ":")).encode()
    decode(raw)
    return raw


class ProtocolTests(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(decode(encode("node-01")), {"v": 1, "type": "heartbeat", "node": "node-01"})

    def test_invalid_frames(self):
        for raw in (b"", b"x"*4097, b"\xff", b"[]", b"{}", b'{"v":1,"v":1,"type":"heartbeat","node":"a"}', b'{"v":true,"type":"heartbeat","node":"a"}'):
            with self.subTest(raw=raw[:32]), self.assertRaises(ValueError):
                decode(raw)

    def test_invalid_nodes(self):
        for node in ("", "a"*65, "../node", 123):
            with self.assertRaises(ValueError):
                encode(node)
