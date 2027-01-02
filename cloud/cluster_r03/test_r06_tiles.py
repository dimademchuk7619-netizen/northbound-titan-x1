import unittest


def tiles(width, height, size=64):
    if any(type(n) is not int or not 1 <= n <= 8192 for n in (width, height, size)):
        raise ValueError("invalid dimensions")
    if ((width+size-1)//size)*((height+size-1)//size) > 65536:
        raise ValueError("too many tiles")
    return [(x,y,min(size,width-x),min(size,height-y))
            for y in range(0,height,size) for x in range(0,width,size)]


class TileTests(unittest.TestCase):
    def test_exact_coverage(self):
        for width,height,size in [(17,13,8),(64,64,16),(1,1,64)]:
            pixels = set()
            for x,y,w,h in tiles(width,height,size):
                for py in range(y,y+h):
                    for px in range(x,x+w):
                        self.assertNotIn((px,py),pixels)
                        pixels.add((px,py))
            self.assertEqual(pixels,{(x,y) for y in range(height) for x in range(width)})

    def test_1080p(self):
        plan = tiles(1920,1080)
        self.assertEqual(len(plan),510)
        self.assertEqual(sum(w*h for x,y,w,h in plan),1920*1080)
        self.assertEqual(plan[-1],(1856,1024,64,56))

    def test_invalid(self):
        for args in [(0,1,1),(8193,1,1),(True,1,1),(8192,8192,1)]:
            with self.assertRaises(ValueError):
                tiles(*args)
