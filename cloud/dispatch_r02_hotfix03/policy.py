"""Experimental bounded band sizing; no changes to HOTFIX02."""
import math

def next_rows(rate, remaining, workers):
    if workers < 1 or remaining < 1:
        raise ValueError("Expected positive worker and row counts")
    if rate is not None and (not math.isfinite(rate) or rate <= 0):
        raise ValueError("Expected finite positive rate")
    target = 60 if rate is None else round(rate * 0.080)
    fair = max(1, math.ceil(remaining / workers))
    return min(remaining, 180, max(1, min(max(15, target), fair)))
