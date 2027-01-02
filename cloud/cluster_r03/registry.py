"""R03 in-memory control-plane prototype. No remote execution or network exposure."""
from dataclasses import dataclass
from threading import RLock
from time import monotonic
import re

@dataclass(frozen=True)
class Worker:
    node_id: str
    cpu: int
    ram_mib: int
    gpu_mib: int
    seen: float

class Registry:
    def __init__(self, ttl=30, clock=monotonic):
        if not 0 < ttl <= 3600:
            raise ValueError("Invalid TTL")
        self.ttl, self.clock = ttl, clock
        self._nodes = {}
        self._lock = RLock()

    def register(self, node_id, cpu, ram_mib, gpu_mib=0):
        if not isinstance(node_id,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",node_id):
            raise ValueError("Invalid node ID")
        for value, low, high in ((cpu,1,4096),(ram_mib,1,16777216),(gpu_mib,0,16777216)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("Invalid resource declaration")
        with self._lock:
            self._prune()
            if node_id not in self._nodes and len(self._nodes)>=1024:
                raise RuntimeError("Registry full")
            self._nodes[node_id] = Worker(node_id,cpu,ram_mib,gpu_mib,self.clock())

    def _prune(self):
        now = self.clock()
        for key in list(self._nodes):
            if now-self._nodes[key].seen >= self.ttl:
                del self._nodes[key]

    def heartbeat(self,node_id):
        with self._lock:
            self._prune()
            w = self._nodes[node_id]
            self._nodes[node_id] = Worker(w.node_id,w.cpu,w.ram_mib,w.gpu_mib,self.clock())

    def snapshot(self):
        with self._lock:
            self._prune()
            return tuple(sorted(self._nodes.values(),key=lambda w:w.node_id))
