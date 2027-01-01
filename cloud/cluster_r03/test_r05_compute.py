import unittest
from concurrent.futures import ProcessPoolExecutor


def compute(task):
    if not isinstance(task, dict) or set(task) != {"op", "start", "end"}:
        raise ValueError("invalid task")
    start, end = task["start"], task["end"]
    if task["op"] != "sum_squares":
        raise ValueError("unsupported operation")
    if type(start) is not int or type(end) is not int or not 0 <= start <= end <= 10_000_000 or end-start > 100_000:
        raise ValueError("invalid range")
    return sum(i*i for i in range(start, end))


class ComputeTests(unittest.TestCase):
    def test_exact_result(self):
        self.assertEqual(compute({"op":"sum_squares","start":0,"end":10}), 285)

    def test_process_partition(self):
        tasks = [{"op":"sum_squares","start":i,"end":i+1000} for i in range(0,4000,1000)]
        with ProcessPoolExecutor(max_workers=2) as pool:
            result = sum(pool.map(compute, tasks))
        self.assertEqual(result, 3999*4000*7999//6)

    def test_reject_invalid(self):
        for task in ({"op":"exec","start":0,"end":1},
                     {"op":"sum_squares","start":0,"end":100001},
                     {"op":"sum_squares","start":True,"end":2},
                     {"op":"sum_squares","start":2,"end":1}):
            with self.assertRaises(ValueError):
                compute(task)
