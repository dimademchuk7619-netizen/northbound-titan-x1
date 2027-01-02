"""Conservative local readiness report; never allocates resources."""
import json
from node_agent import discover
from virtual_storage import inspect, GIB
from virtualization import probe
from vm_config import TARGET, assess

def report(path=".", resource_probe=discover, storage_probe=inspect, vm_probe=probe):
    resources = resource_probe()
    storage = storage_probe(path)
    virtualization = vm_probe()
    capacity = {"vcpu": resources["cpu"], "ram_mib": resources["ram_mib"],
                "disk_gib": storage["plan"]["budget_bytes"] // GIB,
                "vram_mib": resources["gpu_mib"] if resources["gpu_verified"] else None}
    return {"scope": "local_host", "resources": resources, "storage": storage,
            "virtualization": virtualization, "capacity": capacity,
            "target_assessment": assess(TARGET, capacity),
            "graphics_api_verified": False, "gaming_ready_verified": False}

if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
