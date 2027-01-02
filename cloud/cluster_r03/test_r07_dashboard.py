from pathlib import Path
from http.client import HTTPConnection
from threading import Thread
import json
import unittest
from test_r07_api import server_for
from test_r04_recovery import RecoverableScheduler


def dashboard_server(scheduler):
    page = Path(__file__).with_name("dashboard.html").read_bytes()
    server = server_for(scheduler)
    base = server.RequestHandlerClass

    class Handler(base):
        def do_GET(self):
            if self.path != "/":
                return super().do_GET()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(page)

    server.RequestHandlerClass = Handler
    return server


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.scheduler = RecoverableScheduler()
        self.scheduler.register("test-node", 4, 2048)
        self.server = dashboard_server(self.scheduler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.cleanup_server)

    def cleanup_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def get(self, path):
        conn = HTTPConnection(*self.server.server_address, timeout=3)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            return response.status, response.getheader("Content-Type"), response.read()
        finally:
            conn.close()

    def test_dashboard(self):
        status, content_type, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn(b"NORTHBOUND TITAN X1", body)
        self.assertIn(b"/v1/resources", body)

    def test_live_resource_endpoint(self):
        self.scheduler.assign("job", 1, 128)
        status, _, body = self.get("/v1/resources")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["nodes"][0]["free_cpu"], 3)

    def test_no_arbitrary_file_access(self):
        self.assertEqual(self.get("/dashboard.html")[0], 404)
        self.assertEqual(self.get("/../test_r07_api.py")[0], 404)
