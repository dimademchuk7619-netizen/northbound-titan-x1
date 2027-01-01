"""Advisory VM configuration; no allocation or VM launch."""
TARGET = {"vcpu": 64, "ram_mib": 262144, "disk_gib": 4096, "vram_mib": 49152}

def assess(request, capacity):
    missing = {}
    for key in TARGET:
        wanted = request[key]
        available = capacity.get(key)
        if type(wanted) is not int or wanted < 1:
            raise ValueError("Invalid request: " + key)
        if available is not None and (type(available) is not int or available < 0):
            raise ValueError("Invalid capacity: " + key)
        if available is None or available < wanted:
            missing[key] = None if available is None else wanted - available
    return {"request": dict(request), "shortfall": missing,
            "capacity_sufficient": not missing,
            "vm_boot_verified": False, "advisory_only": True}
