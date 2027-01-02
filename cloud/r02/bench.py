"""Compare uncached render+PNG. Run after building both versions."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from statistics import median
from time import perf_counter

root = Path(__file__).resolve().parents[1]
modules = []
for name in ('r01', 'r02'):
    spec = spec_from_file_location(name, root / name / 'server.py')
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    modules.append(module)

for h in (360, 720, 1080):
    for v in (0, 1):
        if modules[0].render(h, v) != modules[1].render(h, v):
            raise ValueError(f'PNG mismatch {h}p view {v}')
    times = [[], []]
    for i in range(8):
        for j in (i % 2, 1 - i % 2):
            start = perf_counter()
            modules[j].render(h, (i // 2) % 2)
            times[j].append(round(1000 * (perf_counter() - start), 2))
    print(h, times, 'median ms', list(map(median, times)), flush=True)
