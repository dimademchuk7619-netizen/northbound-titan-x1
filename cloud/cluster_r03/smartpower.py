"""Host telemetry and conservative admission; no hardware power control."""
from pathlib import Path
from math import isfinite

def cpu_sample(path=Path("/proc/stat")):
    fields=path.read_text().splitlines()[0].split()
    if fields[0]!="cpu":
        raise ValueError("Missing CPU counters")
    values=list(map(int,fields[1:9]))
    if len(values)!=8 or min(values)<0:
        raise ValueError("Invalid CPU counters")
    return sum(values),values[3]+values[4]

def utilization(before,after):
    total=after[0]-before[0]
    idle=after[1]-before[1]
    if total<=0 or not 0<=idle<=total:
        raise ValueError("Invalid sample interval")
    return 1-idle/total

def available_mib(path=Path("/proc/meminfo")):
    for line in path.read_text().splitlines():
        if line.startswith("MemAvailable:"):
            value=int(line.split()[1])
            if value<0:
                raise ValueError("Invalid memory")
            return value//1024
    raise ValueError("Missing MemAvailable")

def admit(cpu_load,free_mib,request_mib,workers,capacity):
    if not isfinite(cpu_load) or not 0<=cpu_load<=1:
        raise ValueError("Invalid CPU load")
    for value,minimum in ((free_mib,0),(request_mib,1),(workers,1),(capacity,1)):
        if type(value) is not int or value<minimum:
            raise ValueError("Invalid resource value")
    return cpu_load<0.85 and free_mib>=request_mib+512 and workers<=capacity
