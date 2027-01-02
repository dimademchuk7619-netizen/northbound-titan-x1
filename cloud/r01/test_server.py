import http.client
import threading
import unittest
from io import BytesIO
from PIL import Image
from server import HTTPServer, Handler, ROUTES


class PreviewTest(unittest.TestCase):
    def test_pipeline(self):
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def get(path, status):
                    conn = http.client.HTTPConnection(*server.server_address, timeout=50)
                    conn.request("GET", path)
                    response = conn.getresponse()
                    self.assertEqual(response.status, status)
                    data = response.read()
                    conn.close()
                    return data
                self.assertIn(b"Cloud Core", get("/", 200))
                get("/frame/4096/0", 404)
                get("/frame/720/2", 404)
                frames = {}
                self.assertEqual(len(ROUTES), 6)
                for path, (h, v) in ROUTES.items():
                    data = get(path, 200)
                    with Image.open(BytesIO(data)) as img:
                        self.assertEqual(img.size, (h*16//9, h))
                        self.assertEqual(img.format, "PNG")
                        self.assertTrue(all(b-a > 60 for a,b in img.getextrema()))
                    frames[h, v] = data
                for h in (360, 720, 1080):
                    self.assertNotEqual(frames[h, 0], frames[h, 1])
                self.assertEqual(get("/frame/360/0", 200), frames[360, 0])
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
