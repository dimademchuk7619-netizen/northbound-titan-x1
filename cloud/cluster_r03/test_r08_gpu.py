import csv
import json
import shutil
import subprocess
import unittest
from unittest.mock import patch


def parse_inventory(raw):
    devices = []
    for row in csv.reader(raw.splitlines(), skipinitialspace=True):
        if not row:
            continue
        if len(row) != 3:
            raise ValueError("invalid GPU inventory")
        name, memory, driver = (v.strip() for v in row)
        mib = int(memory)
        if not name or not driver or mib <= 0:
            raise ValueError("invalid GPU fields")
        devices.append({"name": name, "vram_bytes": mib * 1024**2,
                        "driver": driver})
    return devices


def probe():
    executable = shutil.which("nvidia-smi")
    if executable is None:
        return {"status": "unavailable", "devices": []}
    try:
        result = subprocess.run(
            [executable, "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=True)
        devices = parse_inventory(result.stdout)
        return {"status": "detected" if devices else "unavailable",
                "devices": devices}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"status": "probe_failed", "devices": []}


class GpuTests(unittest.TestCase):
    def test_parse(self):
        devices = parse_inventory("Example GPU, 32768, 555.1\n")
        self.assertEqual(devices[0]["vram_bytes"], 32 * 1024**3)

    def test_invalid(self):
        for raw in ("GPU, unknown, 555", "GPU, -1, 555", "GPU, 32"):
            with self.assertRaises(ValueError):
                parse_inventory(raw)

    @patch("shutil.which", return_value=None)
    def test_missing(self, which):
        self.assertEqual(probe()["status"], "unavailable")

    @patch("shutil.which", return_value="/test/nvidia-smi")
    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired("probe", 5))
    def test_timeout(self, run, which):
        self.assertEqual(probe()["status"], "probe_failed")

    def test_environment(self):
        result = probe()
        self.assertIn(result["status"], ("detected", "unavailable", "probe_failed"))
        print("TITAN_GPU=" + json.dumps(result, sort_keys=True))
