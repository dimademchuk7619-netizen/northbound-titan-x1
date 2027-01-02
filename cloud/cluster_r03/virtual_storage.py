"""Advisory storage planning; never creates or allocates disk images."""
import shutil
from pathlib import Path

GIB = 1024**3
TARGET_BYTES = 4096 * GIB

def plan(request_bytes, free_bytes, reserve_bytes=GIB, committed_bytes=0):
    for value, minimum in ((request_bytes,1),(free_bytes,0),
                           (reserve_bytes,0),(committed_bytes,0)):
        if type(value) is not int or value < minimum:
            raise ValueError("Invalid storage size")
    budget = max(0, free_bytes-reserve_bytes-committed_bytes)
    return {"requested_bytes": request_bytes, "budget_bytes": budget,
            "shortfall_bytes": max(0, request_bytes-budget),
            "fits": request_bytes <= budget, "advisory_only": True,
            "allocated": False}

def inspect(path, request_bytes=TARGET_BYTES):
    directory = Path(path).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Expected directory")
    usage = shutil.disk_usage(directory)
    return {"total_bytes": usage.total, "free_bytes": usage.free,
            "plan": plan(request_bytes, usage.free),
            "physical_ssd_verified": False}
