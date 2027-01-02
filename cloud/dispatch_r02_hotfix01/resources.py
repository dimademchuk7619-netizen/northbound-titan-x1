"""Linux memory estimates, including visible cgroup v2 ancestors."""
from pathlib import Path

MIB = 1024 * 1024


def available(proc=Path("/proc"), root=Path("/sys/fs/cgroup")):
    try:
        info = (proc / "meminfo").read_text().splitlines()
        free = next(int(line.split()[1])*1024 for line in info
                    if line.startswith("MemAvailable:"))
        entries = (proc / "self/cgroup").read_text().splitlines()
        name = next((s[3:] for s in entries if s.startswith("0::")), "/")
        group = root
        # The namespace root may itself be the current cgroup.
        for part in ("", *Path(name.lstrip("/")).parts):
            if part == "..":
                break
            group = group / part
            limit = group / "memory.max"
            if limit.exists():
                cap = limit.read_text().strip()
                if cap != "max":
                    usage = int((group / "memory.current").read_text())
                    free = min(free, int(cap)-usage)
        return max(0, free)
    except (OSError, ValueError, IndexError, StopIteration):
        return None


def admit(needed):
    free = available()
    if free is None or free < needed:
        raise MemoryError(f"Available bytes {free}, required estimate {needed}")
    return free


def next_rows(rate, remaining, workers):
    """Batch work in ~120 ms groups while avoiding tiny final subprocesses."""
    if workers < 1 or remaining < 1:
        raise ValueError("Expected positive worker and row counts")
    # Keep enough first jobs for wide pools, even on a 360p input.
    if rate is None:
        wanted = min(90, remaining // workers)
    else:
        wanted = round(rate * .120 / 15) * 15
    floor = 18 if workers > 6 else 60
    wanted = max(floor, min(180, wanted))
    if remaining <= wanted:
        return remaining
    tail = remaining - wanted
    if tail < floor:
        if remaining <= 180 and (workers == 1 or remaining < floor * 2):
            return remaining
        return remaining // 2
    return wanted
