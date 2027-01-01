import json
import unittest
from test_r04_recovery import RecoverableScheduler


def snapshot(scheduler):
    with scheduler.lock:
        nodes=[]
        for node,(cpu,ram) in sorted(scheduler.nodes.items()):
            jobs=[(c,r) for n,c,r in scheduler.jobs.values() if n==node]
            used_cpu=sum(c for c,r in jobs)
            used_ram=sum(r for c,r in jobs)
            nodes.append({"id":node,"cpu_slots":cpu,"ram_mib":ram,
                          "reserved_cpu":used_cpu,"reserved_ram_mib":used_ram,
                          "free_cpu":cpu-used_cpu,"free_ram_mib":ram-used_ram,
                          "reservations":len(jobs)})
        return {"schema":1,"source":"scheduler_reservations",
                "hardware_verified":False,"gpu":None,
                "nodes":nodes,"active_reservations":len(scheduler.jobs)}


class MonitorTests(unittest.TestCase):
    def test_snapshot(self):
        s=RecoverableScheduler()
        s.register("a",4,2048)
        s.assign("job",2,512)
        report=snapshot(s)
        self.assertEqual(report["nodes"][0]["free_cpu"],2)
        self.assertEqual(report["nodes"][0]["free_ram_mib"],1536)
        self.assertEqual(report["active_reservations"],1)
        self.assertFalse(report["hardware_verified"])
        self.assertIsNone(report["gpu"])
        self.assertEqual(json.loads(json.dumps(report)),report)

    def test_release_and_node_removal(self):
        s=RecoverableScheduler()
        s.register("a",1,512)
        s.assign("job",1,512)
        old=snapshot(s)
        s.release("job")
        self.assertEqual(snapshot(s)["nodes"][0]["free_cpu"],1)
        s.remove_node("a")
        self.assertEqual(snapshot(s)["nodes"],[])
        self.assertEqual(old["active_reservations"],1)

    def test_empty(self):
        self.assertEqual(snapshot(RecoverableScheduler())["active_reservations"],0)
