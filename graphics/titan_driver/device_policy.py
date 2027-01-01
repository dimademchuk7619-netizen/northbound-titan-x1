"""Userspace backend policy, not a kernel driver or Vulkan ICD."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Device:
    name: str
    kind: str
    api: tuple[int, int]
    local_memory_bytes: int
    graphics_queue: bool

def select_device(devices, *, allow_software=False):
    """Select a Vulkan 1.2+ graphics-capable backend; fail closed by default."""
    priority = {"discrete": 3, "integrated": 2, "virtual": 1, "cpu": 0}
    eligible = [
        d for d in devices
        if d.kind in priority and d.graphics_queue and d.api >= (1, 2)
        and d.local_memory_bytes >= 0
        and (allow_software or d.kind in ("discrete", "integrated"))
    ]
    if not eligible:
        raise RuntimeError("No eligible graphics backend")
    return max(eligible, key=lambda d: (priority[d.kind], d.api, d.local_memory_bytes, d.name))
