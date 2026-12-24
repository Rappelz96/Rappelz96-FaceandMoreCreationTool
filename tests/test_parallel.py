import os
import unittest
from unittest import mock

from faceforge import parallel


class ProcessCountTests(unittest.TestCase):
    def count(self, number, free=16 * 1024**3, **env):
        with mock.patch.dict(os.environ, env), mock.patch('os.cpu_count', return_value=16):
            return parallel.processes(number, free=free)

    def test_only_big_amounts_use_processes(self):
        self.assertEqual(self.count(50), 0)
        self.assertEqual(self.count(2000), 8)

    def test_settings_and_memory_limit_the_number(self):
        self.assertEqual(self.count(2000, FACEFORGE_PERF_CPU_THREADS='4'), 4)
        self.assertEqual(self.count(2000, FACEFORGE_PERF_ENERGY_SAVING='1'), 0)
        self.assertEqual(self.count(2000, free=4 * parallel.PER_PROCESS * 2), 4)
        self.assertEqual(self.count(2000, free=parallel.PER_PROCESS), 0)

    def test_results_keep_their_order(self):
        jobs = list(range(100))
        self.assertEqual(parallel.run(abs, jobs, 3), jobs)


if __name__ == '__main__':
    unittest.main()
