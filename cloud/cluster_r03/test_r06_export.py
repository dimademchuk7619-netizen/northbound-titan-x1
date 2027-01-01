import struct
import unittest
import zlib
from test_r06_render import render


def chunk(kind, data):
    return struct.pack("!I",len(data))+kind+data+struct.pack("!I",zlib.crc32(kind+data))


def png(width,height,rgb):
    if any(type(n) is not int or not 1<=n<=8192 for n in (width,height)):
        raise ValueError("invalid dimensions")
    if width*height>2073600 or not isinstance(rgb,bytes) or len(rgb)!=width*height*3:
        raise ValueError("invalid RGB buffer")
    stride=width*3
    rows=b"".join(b"\x00"+rgb[i:i+stride] for i in range(0,len(rgb),stride))
    header=struct.pack("!IIBBBBB",width,height,8,2,0,0,0)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(rows))+chunk(b"IEND",b"")


class ExportTests(unittest.TestCase):
    def test_roundtrip(self):
        w,h=129,73
        rgb=render(w,h)
        data=png(w,h,rgb)
        self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
        offset=8
        parts={}
        while offset<len(data):
            size=struct.unpack_from("!I",data,offset)[0]
            kind=data[offset+4:offset+8]
            payload=data[offset+8:offset+8+size]
            crc=struct.unpack_from("!I",data,offset+8+size)[0]
            self.assertEqual(crc,zlib.crc32(kind+payload))
            parts[kind]=payload
            offset+=12+size
        self.assertEqual(list(parts),[b"IHDR",b"IDAT",b"IEND"])
        self.assertEqual(struct.unpack("!IIBBBBB",parts[b"IHDR"]),(w,h,8,2,0,0,0))
        rows=zlib.decompress(parts[b"IDAT"])
        stride=w*3+1
        self.assertEqual(len(rows),h*stride)
        self.assertEqual(b"".join(rows[i+1:i+stride] for i in range(0,len(rows),stride)),rgb)
        self.assertTrue(all(rows[i]==0 for i in range(0,len(rows),stride)))

    def test_invalid_buffer(self):
        for args in [(1,1,b""),(0,1,b""),(8192,8192,b"")]:
            with self.assertRaises(ValueError):
                png(*args)
