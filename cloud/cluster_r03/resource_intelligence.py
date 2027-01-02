"""Advisory local resource planning; not an allocation or execution service."""
from pathlib import Path
from math import isfinite
from node_agent import discover
from smartpower import available_mib

def memory_headroom(root=Path("/sys/fs/cgroup"), membership=Path("/proc/self/cgroup")):
    group = next(line.split(":", 2)[2] for line in membership.read_text().splitlines()
                 if line.startswith("0::"))
    root = root.resolve()
    current = (root / group.lstrip("/")).resolve()
    if not current.is_dir() or (current != root and root not in current.parents):
        raise RuntimeError("Cannot resolve cgroup")
    headroom = available_mib()
    for folder in (current, *current.parents):
        if folder != root and root not in folder.parents:
            break
        limit = (folder / "memory.max").read_text().strip()
        if limit != "max":
            used = int((folder / "memory.current").read_text())
            headroom = min(headroom, max(0, int(limit)-used)//1048576)
    return headroom

def plan(cpu, free_mib, job_mib, requested_workers, cpu_load, reserve_mib=512):
    for value, minimum in ((cpu,0),(free_mib,0),(job_mib,1),
                           (requested_workers,1),(reserve_mib,0)):
        if type(value) is not int or value < minimum:
            raise ValueError("Invalid resource input")
    if not isfinite(cpu_load) or not 0 <= cpu_load <= 1:
        raise ValueError("Invalid load")
    budget = max(0, free_mib-reserve_mib)
    workers = min(cpu, requested_workers, budget//job_mib)
    if cpu_load >= 0.85:
        workers = 0
    return {"recommended_workers": workers, "admitted": workers > 0,
            "memory_budget_mib": budget, "advisory_only": True}

def local_plan(job_mib, requested_workers, cpu_load):
    resources = discover()
    return plan(resources["cpu"], memory_headroom(), job_mib,
                requested_workers, cpu_load)
