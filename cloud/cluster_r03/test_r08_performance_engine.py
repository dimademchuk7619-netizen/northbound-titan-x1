import unittest
from performance_engine import measure_buffers, measure_filesystem

class PerformanceEngineTests(unittest.TestCase):
    def test_buffer_copy(self):
        result = measure_buffers(1, 1)
        self.assertGreater(result["mib_per_second"], 0)
        self.assertEqual(result["working_set_mib"], 2)

    def test_filesystem(self):
        result = measure_filesystem(1)
        self.assertGreater(result["write_mib_s"], 0)
        self.assertGreater(result["read_mib_s"], 0)
        self.assertTrue(result["read_may_be_cached"])

    def test_bounds(self):
        for value in (0, 33, True, 1.5):
            with self.assertRaises(ValueError):
                measure_buffers(value)
            with self.assertRaises(ValueError):
                measure_filesystem(value)
        with self.assertRaises(ValueError):
            measure_buffers(1, 6)

if __name__ == "__main__":
    unittest.main()
