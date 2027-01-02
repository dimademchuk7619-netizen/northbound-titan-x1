"""Local Linux resource probe; no network access or remote execution."""
import os
from pathlib import Path
import json

def discover(root=Path("/sys/fs/cgroup"), meminfo=Path("/proc/meminfo")):
    cpu=len(os.sched_getaffinity(0))
    ram=int(next(line.split()[1] for line in meminfo.read_text().splitlines()
                 if line.startswith("MemTotal:")))//1024
    # Account for limits at the current cgroup and its ancestors.
    group=next(line.split(":",2)[2] for line in Path("/proc/self/cgroup").read_text().splitlines()
               if line.startswith("0::"))
    current=root/group.lstrip("/")
    if not current.is_dir():
        raise RuntimeError("Cannot resolve cgroup v2")
    for folder in (current,*current.parents):
        if folder != root and root not in folder.parents:
            break
        quota,period=(folder/"cpu.max").read_text().split() if (folder/"cpu.max").exists() else ("max","1")
        if quota!="max":
            cpu=min(cpu,int(quota)//int(period))
        limit=folder/"memory.max"
        if limit.exists():
            value=limit.read_text().strip()
            if value!="max":
                ram=min(ram,int(value)//1048576)
    return {"cpu":cpu,"ram_mib":ram,"gpu_mib":0,"gpu_verified":False}

if __name__=="__main__":
    print(json.dumps(discover(),sort_keys=True))
