"""Alternate fixed and adaptive bands on the same three workers."""
import statistics
import sys
import time
from dispatch import dispatch

if __name__ == "__main__":
    ports = list(map(int, sys.argv[1:]))
    results = {"fixed": [], "auto": []}
    for i in range(8):
        previous = None
        for mode in (("fixed", "auto") if i%2 == 0 else ("auto", "fixed")):
            start = time.perf_counter()
            data, counts, errors = dispatch(ports, 1080, (i//2)%2,
                                            90 if mode == "fixed" else None)
            elapsed = round(1000*(time.perf_counter()-start), 2)
            if errors or (previous is not None and data != previous):
                raise RuntimeError(f"Invalid comparison {errors}")
            previous = data
            results[mode].append(elapsed)
    for mode, samples in results.items():
        print(mode, samples, "median ms", statistics.median(samples))
