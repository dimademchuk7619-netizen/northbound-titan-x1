import os
import platform
import shutil
import unittest
import json

TARGET = {"logical_cpu":64,"ram_bytes":256*1024**3,
          "vram_bytes":32*1024**3,"storage_bytes":4*10**12}


def inventory(path="."):
    ram=None
    try:
        pages=os.sysconf("SC_PHYS_PAGES")
        size=os.sysconf("SC_PAGE_SIZE")
        if pages>0 and size>0:
            ram=pages*size
    except (AttributeError, OSError, ValueError):
        pass
    return {"os":platform.system(),
            "logical_cpu":os.cpu_count(),
            "ram_bytes":ram,
            "filesystem_total_bytes":shutil.disk_usage(path).total,
            "storage_bytes":None,"vram_bytes":None,
            "source":"local_os_visible_inventory",
            "allocation_verified":False}


def compare(data):
    result={}
    for key, target in TARGET.items():
        value=data.get(key)
        result[key]={"target":target,"observed":value,
                     "status":"unknown" if value is None else
                     ("meets_target" if value>=target else "below_target")}
    return result


class HardwareTests(unittest.TestCase):
    def test_unknown(self):
        self.assertTrue(all(x["status"]=="unknown" for x in compare({}).values()))

    def test_thresholds(self):
        self.assertEqual(compare(TARGET)["logical_cpu"]["status"],"meets_target")
        self.assertEqual(compare({"logical_cpu":8})["logical_cpu"]["status"],"below_target")

    def test_local_inventory(self):
        data=inventory()
        self.assertGreater(data["filesystem_total_bytes"],0)
        self.assertIsNone(data["vram_bytes"])
        self.assertFalse(data["allocation_verified"])
        print("TITAN_HARDWARE="+json.dumps({"inventory":data,"comparison":compare(data)},sort_keys=True))
