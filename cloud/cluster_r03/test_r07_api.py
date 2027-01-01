import json
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from http.client import HTTPConnection
from threading import Thread
from test_r07_monitor import snapshot
from test_r04_recovery import RecoverableScheduler


def server_for(scheduler):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path=="/health":
                status,body=200,{"status":"ok"}
            elif self.path=="/v1/resources":
                status,body=200,snapshot(scheduler)
            else:
                status,body=404,{"error":"not found"}
            raw=json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def setup(self):
            self.request.settimeout(2)
            super().setup()

        def log_message(self,*args):
            pass

    return HTTPServer(("127.0.0.1",0),Handler)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.scheduler=RecoverableScheduler()
        self.scheduler.register("a",2,1024)
        self.server=server_for(self.scheduler)
        self.thread=Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.cleanup_server)

    def cleanup_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(self,method,path):
        conn=HTTPConnection(*self.server.server_address,timeout=3)
        try:
            conn.request(method,path)
            response=conn.getresponse()
            return response.status,response.read()
        finally:
            conn.close()

    def test_health(self):
        status,body=self.request("GET","/health")
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),{"status":"ok"})

    def test_resources(self):
        self.scheduler.assign("job",1,128)
        status,body=self.request("GET","/v1/resources")
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["nodes"][0]["free_cpu"],1)

    def test_unknown_and_read_only(self):
        self.assertEqual(self.request("GET","/missing")[0],404)
        self.assertEqual(self.request("POST","/v1/resources")[0],501)
        self.assertEqual(len(self.scheduler.nodes),1)
