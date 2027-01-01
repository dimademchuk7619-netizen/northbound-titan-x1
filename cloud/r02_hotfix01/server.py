"""Single-job, loopback-only preview server. Python 3.10+ on Linux."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import struct
import subprocess
import time
import zlib

ENGINE = Path(__file__).resolve().with_name("ray")
ROUTES = {f"/frame/{h}/{v}": (h, v) for h in (360, 720, 1080) for v in (0, 1)}
PAGE = """<!doctype html><html lang="uk"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TITAN X1 · Cloud Core R02 HOTFIX01</title>
<style>body{background:#071318;color:#e5f5fa;font:17px system-ui;margin:5vh auto;padding:0 4%;max-width:1080px}
small{color:#70edce;letter-spacing:2px}img{background:#12232c;display:block;width:100%;aspect-ratio:16/9;border-radius:16px;margin:20px 0}
button,select{padding:12px;border:0;border-radius:9px;font:inherit;background:#20313b;color:white;margin:4px 0}
button{background:#70edce;color:#061a1b;font-weight:bold}button:disabled{opacity:.5}p{color:#b0cad5}</style>
<small>NORTHBOUND / TITAN X1</small><h1>Cloud Core R02 HOTFIX01</h1>
<p>RayCore · Серверний CPU · 4 вибірки на піксель · 2 відбиття</p>
<img id="frame" alt="Попередній перегляд сцени">
<form><select aria-label="Роздільність" id="size"><option>360</option><option selected>720</option><option>1080</option></select> p
<select aria-label="Ракурс" id="angle"><option value="0">Камера A</option><option value="1">Камера B</option></select>
<button>Створити кадр</button></form><p role="status" id="result"></p>
<script>
const form=document.querySelector('form'), result=document.querySelector('#result'), frame=document.querySelector('#frame');
form.onsubmit=async e=>{
 e.preventDefault();
 const path='./frame/'+document.querySelector('#size').value+'/'+document.querySelector('#angle').value;
 for(const el of form.elements)el.disabled=true;
 result.textContent='Сервер обчислює кадр…';
 try{
  const res=await fetch(path);
  if(!res.ok)throw Error(res.status);
  const old=frame.src;
  frame.src=URL.createObjectURL(await res.blob());
  if(old)URL.revokeObjectURL(old);
  await frame.decode();
  result.textContent=frame.naturalWidth+' × '+frame.naturalHeight+(res.headers.get('X-Frame-Cache')==='HIT'?' · Кеш із чергою, ':' · Черга, рендер і PNG, ')+res.headers.get('X-Frame-Ms')+' мс';
 }catch(err){result.textContent='Не вдалося отримати кадр. '+err}
 finally{for(const el of form.elements)el.disabled=false}
};
form.requestSubmit();
</script></html>""".encode()


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def render(h, view):
    width = h * 16 // 9
    stride = width * 3
    rgb = subprocess.check_output([ENGINE, str(h), str(view)], timeout=45)
    if len(rgb) != stride*h:
        raise ValueError("Incomplete RGB output")
    rows = b"".join(b"\0" + rgb[i:i+stride] for i in range(0, len(rgb), stride))
    header = struct.pack(">IIBBBBB", width, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows, 2)) + chunk(b"IEND", b""))


class HTTPServer(ThreadingHTTPServer):
    def __init__(self, *args, **kwargs):
        self.slots = threading.BoundedSemaphore(12)
        self.job = threading.Lock()
        self.cache_lock = threading.Lock()
        self.cache = {}  # Only the six immutable ROUTES can be cached.
        super().__init__(*args, **kwargs)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(5)
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def warm(self):
        for view in (0, 1):
            self.frame((1080, view))

    def frame(self, key):
        # Immutable hits must bypass the compute queue, even when it is full.
        with self.cache_lock:
            if key in self.cache:
                return self.cache[key], "HIT"
        if not self.job.acquire(timeout=10):
            raise TimeoutError("Render busy")
        try:
            with self.cache_lock:
                if key in self.cache:
                    return self.cache[key], "HIT"
            data = render(*key)
            with self.cache_lock:
                self.cache[key] = data
            return data, "MISS"
        finally:
            self.job.release()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            self.respond()
        except (ConnectionError, TimeoutError):
            self.close_connection = True

    def respond(self):
        cache = "NONE"
        start = time.monotonic()
        if self.path == "/":
            data, mime = PAGE, "text/html; charset=utf-8"
        elif self.path in ROUTES:
            try:
                data, cache = self.server.frame(ROUTES[self.path])
                mime = "image/png"
            except (OSError, ValueError, subprocess.SubprocessError):
                self.send_error(503, "Render failed")
                return
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Cache", cache)
        self.send_header("X-Frame-Ms", str(round((time.monotonic()-start)*1000)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8765), Handler) as server:
        server.warm()
        server.serve_forever()
