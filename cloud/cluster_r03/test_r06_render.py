import unittest
from concurrent.futures import ProcessPoolExecutor
from test_r06_tiles import tiles


def render_tile(tile):
    x,y,w,h = tile
    return tile, bytes(c for py in range(y,y+h) for px in range(x,x+w)
                       for c in (px%256,py%256,(px^py)%256))


def render(width,height,workers=2):
    if type(workers) is not int or not 1 <= workers <= 4:
        raise ValueError("invalid worker count")
    plan = tiles(width,height,64)
    if width*height > 2073600:
        raise ValueError("prototype pixel budget exceeded")
    image = bytearray(width*height*3)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for (x,y,w,h), data in pool.map(render_tile,plan):
            for row in range(h):
                offset = ((y+row)*width+x)*3
                image[offset:offset+w*3] = data[row*w*3:(row+1)*w*3]
    return bytes(image)


class RenderTests(unittest.TestCase):
    def test_exact_parallel_output(self):
        w,h=129,73
        expected=bytes(c for y in range(h) for x in range(w)
                       for c in (x%256,y%256,(x^y)%256))
        self.assertEqual(render(w,h,2),expected)
        self.assertEqual(render(w,h,1),expected)

    def test_one_pixel(self):
        self.assertEqual(render(1,1),b"\x00\x00\x00")

    def test_limits(self):
        for args in [(1921,1080,2),(64,64,5),(0,64,2)]:
            with self.assertRaises(ValueError):
                render(*args)
