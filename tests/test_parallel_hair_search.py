import unittest
from concurrent.futures import Future
from concurrent.futures.process import BrokenProcessPool
from unittest import mock

from faceforge import parallel
from tools import photo2face


class Pool:
    """Stands in for the process pool: runs at once, can break at one job."""

    def __init__(self, broken_at=None, **_kw):
        self.broken_at, self.submitted, self.closed = broken_at, [], False

    def submit(self, function, job):
        self.submitted.append(job)
        future = Future()
        if job == self.broken_at:
            future.set_exception(BrokenProcessPool())
        else:
            future.set_result(function(job))
        return future

    def shutdown(self, **_kw):
        self.closed = True


class OrderedTest(unittest.TestCase):
    def test_keeps_order_and_computes_only_a_little_ahead(self):
        pool = Pool()
        with mock.patch.object(parallel, 'ProcessPoolExecutor', lambda **kw: pool):
            results = parallel.ordered(str, list(range(50)), 3)
            self.assertEqual([next(results) for _ in range(4)], ['0', '1', '2', '3'])
            results.close()
        self.assertLess(len(pool.submitted), 12)
        self.assertTrue(pool.closed)

    def test_ends_early_when_the_processes_break(self):
        with mock.patch.object(parallel, 'ProcessPoolExecutor', lambda **kw: Pool(broken_at=2)):
            self.assertEqual(list(parallel.ordered(str, list(range(5)), 2)), ['0', '1'])


class TryDonorsTest(unittest.TestCase):
    def run_search(self, processes, ahead):
        with mock.patch.object(photo2face, 'build_processes', return_value=processes), \
                mock.patch.object(photo2face, '_try_donor', lambda job, state: 'here ' + job), \
                mock.patch.object(parallel, 'ordered', lambda *a, **kw: (x for x in ahead)):
            return list(photo2face.try_donors(['a', 'b', 'c'], {}))

    def test_one_process_works_here(self):
        self.assertEqual(self.run_search(1, []), ['here a', 'here b', 'here c'])

    def test_what_the_processes_did_not_do_is_done_here(self):
        self.assertEqual(self.run_search(4, [('', 'there a')]), ['there a', 'here b', 'here c'])


if __name__ == '__main__':
    unittest.main()
