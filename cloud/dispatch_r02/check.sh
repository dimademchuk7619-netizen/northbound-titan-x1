#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -Wall -Wextra -Werror -pthread ../r02_hotfix01/ray.cpp -o ../r02_hotfix01/ray
g++ -std=c++17 -O3 -Wall -Wextra -Werror ../dispatch_r01/tile.cpp -o tile
python3 test_dispatch.py
tmp=$(mktemp -d)
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait || true
  rm -rf -- "$tmp"
}
trap cleanup EXIT
for port in 18761 18762 18763; do
  python3 dispatch.py worker "$port" &
  pids+=("$!")
done
sleep 1
for pid in "${pids[@]}"; do kill -0 "$pid"; done
python3 dispatch.py frame "$tmp/preview.png" 18761 18762 18763 --height 1080
python3 - "$tmp/preview.png" <<'PY'
from PIL import Image
import sys, subprocess
with Image.open(sys.argv[1]) as image:
    if image.tobytes() != subprocess.check_output(["../r02_hotfix01/ray", "1080", "0"]):
        raise ValueError("CLI output mismatch")
print("CLI pixels OK")
PY
python3 dispatch.py frame "$tmp/auto.png" 18761 18762 18763 --height 1080 --auto
cmp "$tmp/preview.png" "$tmp/auto.png"
if [[ "${1:-}" == "--bench" ]]; then python3 benchmark.py 18761 18762 18763; fi
