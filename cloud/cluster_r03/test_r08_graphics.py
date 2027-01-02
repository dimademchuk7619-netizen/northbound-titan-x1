import platform
import shutil
import subprocess
import json
import re
import unittest
from unittest.mock import patch


def graphics():
    report={"vulkan":"unknown","vulkan_instance_version":None,
            "directx12":"not_tested" if platform.system()=="Windows" else "not_applicable",
            "ray_tracing":"unknown","hardware_acceleration":"unknown"}
    executable=shutil.which("vulkaninfo")
    if executable is None:
        report["vulkan"]="tool_unavailable"
        return report
    try:
        result=subprocess.run([executable,"--summary"],capture_output=True,
                              text=True,timeout=10,check=True)
        version=re.search(r"Vulkan Instance Version:\s*(\d+\.\d+\.\d+)",result.stdout)
        if version:
            report["vulkan"]="instance_reported"
            report["vulkan_instance_version"]=version.group(1)
        else:
            report["vulkan"]="unverified"
    except (OSError,subprocess.SubprocessError):
        report["vulkan"]="probe_failed"
    return report


class GraphicsTests(unittest.TestCase):
    @patch("shutil.which",return_value=None)
    def test_missing(self,which):
        self.assertEqual(graphics()["vulkan"],"tool_unavailable")

    @patch("shutil.which",return_value="/test/vulkaninfo")
    @patch("subprocess.run")
    def test_version(self,run,which):
        run.return_value=subprocess.CompletedProcess([],0,"Vulkan Instance Version: 1.3.280","")
        report=graphics()
        self.assertEqual(report["vulkan_instance_version"],"1.3.280")
        self.assertEqual(report["hardware_acceleration"],"unknown")

    @patch("shutil.which",return_value="/test/vulkaninfo")
    @patch("subprocess.run",side_effect=subprocess.TimeoutExpired("probe",10))
    def test_timeout(self,run,which):
        self.assertEqual(graphics()["vulkan"],"probe_failed")

    def test_environment(self):
        report=graphics()
        self.assertEqual(report["ray_tracing"],"unknown")
        print("TITAN_GRAPHICS="+json.dumps(report,sort_keys=True))
