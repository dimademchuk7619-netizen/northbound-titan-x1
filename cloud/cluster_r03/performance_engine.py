"""Local measured benchmarks; no GPU or remote capacity claims."""
import hashlib
import json
import os
import tempfile
import time
from performance import calibrate

def measure_buffers(mib=8, repeats=3):
    if type(mib) is not int or not 1 <= mib <= 32:
        raise ValueError("mib must be 1..32")
    if type(repeats) is not int or not 1 <= repeats <= 5:
        raise ValueError("repeats must be 1..5")
    size = mib * 1024 * 1024
    source = bytes([173]) * size
    target = bytearray(size)
    start = time.perf_counter()
    for _ in range(repeats):
        target[:] = source
    elapsed = time.perf_counter() - start
    if target != source:
        raise RuntimeError("Copy verification failed")
    return {"mib_per_second": mib * repeats / max(elapsed, 1e-9),
            "working_set_mib": mib * 2, "kind": "buffer_copy_not_dram_bandwidth"}

def measure_filesystem(mib=8):
    if type(mib) is not int or not 1 <= mib <= 32:
        raise ValueError("mib must be 1..32")
    data = os.urandom(mib * 1024 * 1024)
    expected = hashlib.sha256(data).digest()
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, "benchmark.bin")
        start = time.perf_counter()
        with open(path, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        write = time.perf_counter() - start
        start = time.perf_counter()
        with open(path, "rb") as stream:
            actual = stream.read()
        read = time.perf_counter() - start
        if hashlib.sha256(actual).digest() != expected:
            raise RuntimeError("Filesystem verification failed")
    return {"write_mib_s": mib / max(write, 1e-9),
            "read_mib_s": mib / max(read, 1e-9),
            "read_may_be_cached": True, "size_mib": mib}

def report():
    cpu = calibrate()
    baseline = cpu["median_seconds"][1]
    cpu["speedup"] = {w: baseline / max(t, 1e-9)
                      for w, t in cpu["median_seconds"].items()}
    cpu["parallel_efficiency"] = {w: s / w for w, s in cpu["speedup"].items()}
    return {"scope": "local_execution_environment", "cpu": cpu,
            "memory": measure_buffers(), "filesystem": measure_filesystem(),
            "gpu_verified": False}

if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
