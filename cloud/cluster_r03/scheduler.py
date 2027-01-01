"""Local scheduler prototype; reservations do not execute jobs."""
from dataclasses import dataclass
from threading import RLock
from uuid import uuid4

@dataclass(frozen=True)
class Reservation:
    token: str
    node_id: str
    cpu: int
    ram_mib: int
    gpu_mib: int

class Scheduler:
    def __init__(self, registry):
        self.registry = registry
        self._lock = RLock()
        self._leases = {}

    def reserve(self, cpu, ram_mib, gpu_mib=0):
        for value, minimum in ((cpu,1),(ram_mib,1),(gpu_mib,0)):
            if type(value) is not int or value < minimum:
                raise ValueError("Invalid request")
        with self._lock:
            if len(self._leases) >= 4096:
                return None
            candidates = []
            for node in self.registry.snapshot():
                used = [v for v in self._leases.values() if v.node_id == node.node_id]
                free = (node.cpu-sum(v.cpu for v in used),
                        node.ram_mib-sum(v.ram_mib for v in used),
                        node.gpu_mib-sum(v.gpu_mib for v in used))
                if all(a>=b for a,b in zip(free,(cpu,ram_mib,gpu_mib))):
                    candidates.append((free[2]-gpu_mib,free[0]-cpu,free[1]-ram_mib,node.node_id))
            if not candidates:
                return None
            node_id = min(candidates)[-1]
            lease = Reservation(uuid4().hex,node_id,cpu,ram_mib,gpu_mib)
            self._leases[lease.token] = lease
            return lease

    def release(self, token):
        with self._lock:
            return self._leases.pop(token,None) is not None
