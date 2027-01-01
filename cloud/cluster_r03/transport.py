"""Loopback-only HTTPS prototype; certificates supplied by operator."""
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import ssl

MAX_BODY=16384

def server_context(cert,key):
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(cert,key)
    return ctx

def client_context(ca):
    ctx=ssl.create_default_context(cafile=ca)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_3
    return ctx

def make_server(gateway,context,port=0):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(3)
            super().setup()
        def do_POST(self):
            result={"ok":False,"error":"invalid_request"}
            status=400
            try:
                if self.path!="/v1/node" or self.headers.get("Transfer-Encoding"):
                    raise ValueError()
                lengths=self.headers.get_all("Content-Length",[])
                if len(lengths)!=1:
                    raise ValueError()
                size=int(lengths[0])
                if not 0<size<=MAX_BODY:
                    raise ValueError()
                body=self.rfile.read(size)
                if len(body)!=size:
                    raise ValueError()
                data=json.loads(body)
                if not isinstance(data,dict) or set(data)!={"message","signature"}:
                    raise ValueError()
                result=gateway.handle(data["message"],data["signature"])
                status=200 if result["ok"] else 403
            except (ValueError,TypeError,RecursionError,OSError):
                pass
            payload=json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(payload)))
            self.send_header("Connection","close")
            self.end_headers()
            self.wfile.write(payload)
        def log_message(self,*args):
            pass
    class Server(HTTPServer):
        def get_request(self):
            sock,addr=super().get_request()
            sock.settimeout(3)
            try:
                return context.wrap_socket(sock,server_side=True),addr
            except OSError:
                sock.close()
                raise
    return Server(("127.0.0.1",port),Handler)

def send(port,context,message,signature):
    data=json.dumps({"message":message,"signature":signature}).encode()
    if len(data)>MAX_BODY:
        raise ValueError("Message too large")
    conn=http.client.HTTPSConnection("localhost",port,context=context,timeout=5)
    try:
        conn.request("POST","/v1/node",body=data,headers={"Content-Type":"application/json"})
        response=conn.getresponse()
        body=response.read(MAX_BODY+1)
        if len(body)>MAX_BODY:
            raise ValueError("Response too large")
        return response.status,json.loads(body)
    finally:
        conn.close()
