"""Single-owner node lifecycle; transport and resource probe injected."""
import time
import secrets
from auth import sign

class Lifecycle:
    def __init__(self,node_id,key,probe,send,clock=time.time):
        self.node_id=node_id
        self.key=key
        self.probe=probe
        self.send=send
        self.clock=clock
        self.online=False
        self.delay=1
        self.stopped=False

    def tick(self):
        if self.stopped:
            return None
        try:
            if self.online:
                payload={"op":"heartbeat"}
            else:
                resources=self.probe()
                payload={"op":"register",**{k:resources[k] for k in ("cpu","ram_mib","gpu_mib")}}
            message={"node_id":self.node_id,"timestamp":int(self.clock()),"nonce":secrets.token_hex(16),"payload":payload}
            status,result=self.send(message,sign(self.key,message))
            if status==200 and result.get("ok") is True:
                self.online=True
                self.delay=1
                return 10
        except (OSError,ValueError,KeyError,RuntimeError):
            pass
        self.online=False
        wait=self.delay
        self.delay=min(30,self.delay*2)
        return wait

    def stop(self):
        self.stopped=True
        self.online=False
