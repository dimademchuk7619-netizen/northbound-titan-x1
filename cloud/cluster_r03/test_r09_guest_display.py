import json
import io
import struct
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from PIL import Image

@unittest.skipUnless(os.environ.get("TITAN_REAL_VM") == "1", "opt-in QEMU integration")
class GuestDisplayTest(unittest.TestCase):
    def test_guest_frame(self):
        qemu = shutil.which("qemu-system-x86_64")
        self.assertIsNotNone(qemu)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            disk = root / "boot.img"
            # BIOS mode 13h, fill 64000 VGA pixels with palette index 4.
            guest = bytes.fromhex("b8 13 00 cd 10 b8 00 a0 8e c0 31 ff b9 00 fa b0 04 fc f3 aa 30 e4 cd 16 3c 61 75 f8 b8 00 a0 8e c0 31 ff b9 00 fa b0 02 fc f3 aa fa f4 eb fd")
            disk.write_bytes(guest.ljust(510,b"\x00")+b"\x55\xaa")
            sock = root / "qmp"
            frame = root / "frame.ppm"
            p = subprocess.Popen([qemu,"-accel","tcg","-m","64","-display","none",
                "-nic","none","-serial","none","-monitor","none","-boot","order=c",
                "-qmp",f"unix:{sock},server=on,wait=off",
                "-drive",f"file={disk},format=raw,if=ide"], stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                deadline = time.monotonic()+15
                while not sock.exists() and time.monotonic()<deadline:
                    time.sleep(.05)
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(3)
                    s.connect(str(sock))
                    with s.makefile("rwb") as stream:
                        json.loads(stream.readline())
                        def command(name,args=None):
                            msg={"execute":name}
                            if args is not None: msg["arguments"]=args
                            stream.write(json.dumps(msg).encode()+b"\n")
                            stream.flush()
                            while True:
                                response=json.loads(stream.readline())
                                if "error" in response: raise RuntimeError(response)
                                if "return" in response: return response["return"]
                        command("qmp_capabilities")
                        mice=command("query-mice")
                        self.assertTrue(mice,"No virtual pointer device")
                        command("input-send-event",{"events":[{"type":"rel","data":{"axis":"x","value":12}},{"type":"rel","data":{"axis":"y","value":8}},{"type":"btn","data":{"down":True,"button":"left"}},{"type":"btn","data":{"down":False,"button":"left"}}]})
                        matched=False
                        while time.monotonic()<deadline:
                            command("screendump",{"filename":str(frame)})
                            with Image.open(frame) as im:
                                rgb=im.convert("RGB")
                                red,green,blue=rgb.getpixel((rgb.width//2,rgb.height//2))
                                matched=red>100 and green<30 and blue<30
                            if matched: break
                            time.sleep(.2)
                        self.assertTrue(matched,"Guest VGA red framebuffer not observed")
                        # Client requests input over TCP; host applies it to QEMU.
                        before=rgb.copy()
                        with socket.socket() as listener:
                            listener.bind(("127.0.0.1",0))
                            listener.listen(1)
                            listener.settimeout(3)
                            with socket.create_connection(listener.getsockname(),timeout=3) as client:
                                with listener.accept()[0] as server:
                                    server.settimeout(3)
                                    with client.makefile("rb") as wire, server.makefile("rb") as requests:
                                        def transfer(image,sequence):
                                            encoded=io.BytesIO()
                                            image.save(encoded,format="PNG")
                                            payload=encoded.getvalue()
                                            self.assertLess(len(payload),4*1024*1024)
                                            server.sendall(struct.pack("!II",sequence,len(payload))+payload)
                                            number,size=struct.unpack("!II",wire.read(8))
                                            self.assertEqual((number,size),(sequence,len(payload)))
                                            with Image.open(io.BytesIO(wire.read(size))) as decoded:
                                                self.assertEqual(decoded.convert("RGB").tobytes(),image.tobytes())
                                        transfer(before,0)
                                        client.sendall(b"KEY a\n")
                                        self.assertEqual(requests.readline(32),b"KEY a\n")
                                        command("send-key",{"keys":[{"type":"qcode","data":"a"}]})
                                        deadline=time.monotonic()+10
                                        changed=False
                                        while time.monotonic()<deadline:
                                            command("screendump",{"filename":str(frame)})
                                            with Image.open(frame) as im:
                                                after=im.convert("RGB")
                                            pixel=after.getpixel((after.width//2,after.height//2))
                                            if pixel[1]>100 and pixel[0]<30 and pixel[2]<30:
                                                changed=True
                                                break
                                            time.sleep(.2)
                                        self.assertTrue(changed,"Guest did not react to client input")
                                        self.assertNotEqual(before.tobytes(),after.tobytes())
                                        transfer(after,1)
            finally:
                p.terminate()
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
