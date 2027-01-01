"""Read-only capability diagnostics, not a VM launcher."""
import json
import os
import platform
import shutil
import stat
from pathlib import Path

def probe(cpuinfo=Path("/proc/cpuinfo"), device=Path("/dev/kvm")):
    flags = set()
    if cpuinfo.is_file():
        for line in cpuinfo.read_text().splitlines():
            key, sep, value = line.partition(":")
            if sep and key.strip() == "flags":
                flags.update(value.split())
    try:
        is_device = stat.S_ISCHR(device.stat().st_mode)
    except OSError:
        is_device = False
    accessible = is_device and os.access(device, os.R_OK | os.W_OK)
    qemu = shutil.which("qemu-system-x86_64") or shutil.which("qemu-system-aarch64")
    return {"os": platform.system(), "architecture": platform.machine(),
            "cpu_virtualization_flag": bool(flags & {"vmx", "svm"}),
            "kvm_character_device": is_device, "kvm_access_hint": accessible,
            "qemu_present": bool(qemu), "vm_boot_verified": False,
            "gpu_passthrough_verified": False}

if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
