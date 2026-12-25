import importlib.machinery
import importlib.util
import os
import queue
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from faceforge.build_clock import BuildClock
from faceforge import parallel
from faceforge.pause import Gate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GB = 1024**3

# stands in for tools/photo2face.py: says which steps it reaches and when it ran
FAKE = '''
import sys, time
out, pid = sys.argv[sys.argv.index('--out') + 1], sys.argv[sys.argv.index('--id') + 1]
started = time.time()
print('@@STEP 3/8 hair', flush=True)
time.sleep(float(sys.argv[sys.argv.index('--sleep') + 1]))
open(out + '/' + pid + '.txt', 'w').write('%f %f' % (started, time.time()))
sys.exit(1 if pid == '13' else 0)
'''


def command(out, pid, *extra):
    return ['python', 'photo2face.py', '--out', out, '--id', str(pid), *extra]


class HowManyTest(unittest.TestCase):
    def count(self, commands, stored=None, free=50 * GB, cores=16):
        return parallel.faces(commands, stored, free, cores)

    def test_up_to_four_by_free_memory_and_cores(self):
        many = [command('o', n) for n in range(10)]
        self.assertEqual(self.count(many), 4)
        self.assertEqual(self.count(many, free=9 * GB), 2)
        self.assertEqual(self.count(many, free=2 * GB), 1)
        self.assertEqual(self.count(many, cores=4), 1)
        self.assertEqual(self.count(many[:3]), 3)

    def test_one_after_another_when_it_would_not_be_safe(self):
        two = [command('o', 1), command('o', 2)]
        self.assertEqual(self.count(two, {'energy_saving': True}), 1)
        self.assertEqual(self.count([command('o', 1), command('o', 1)]), 1)
        self.assertEqual(self.count([command('o', 1, '--best-of', '8'), command('o', 2)]), 1)
        self.assertEqual(self.count([command('o', 1), ['python', 'touchup.py']]), 1)


def load_app():
    loader = importlib.machinery.SourceFileLoader('faceforge_app_at_once', os.path.join(ROOT, 'FaceForge.pyw'))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module.App


class Runner:
    """The parts of the window that running jobs needs."""

    def __init__(self, app):
        for name in ('run_jobs', 'run_job', 'stop', 'run_clock_for'):
            setattr(self, name, getattr(app, name).__get__(self))
        self.q, self.gate, self.stop_flag = queue.Queue(), Gate(), threading.Event()
        self.procs, self.proc_lock = set(), threading.Lock()
        self.rows = {}

    def t(self, key, **_kw):
        return key

    def build_times(self):
        return BuildClock(os.path.join(tempfile.gettempdir(), 'no-learned-build-times.json'))

    def task_environment(self, _cfg):
        return dict(os.environ)

    def export_face(self, _row, _cfg):
        return None

    def messages(self):
        out = []
        while not self.q.empty():
            out.append(self.q.get())
        return out


class RunJobsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_app()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = folder.name
        self.script = os.path.join(self.out, 'photo2face.py')
        with open(self.script, 'w', encoding='utf-8') as stream:
            stream.write(FAKE)

    def jobs(self, ids, sleep=0.6):
        return [(str(n), ([sys.executable, self.script, '--out', self.out, '--id', str(n), '--sleep', str(sleep)],
                          'face %s' % n)) for n in ids]

    def times(self, n):
        with open(os.path.join(self.out, '%s.txt' % n)) as stream:
            return tuple(map(float, stream.read().split()))

    def run_with(self, number, runner, jobs):
        with mock.patch.object(parallel, 'faces', return_value=number):
            runner.run_jobs(jobs, {'out': self.out})
        return runner.messages()

    def test_several_at_once_and_one_failure(self):
        messages = self.run_with(3, Runner(self.app), self.jobs([11, 12, 13, 14], sleep=2.0))   # long enough to overlap on a busy computer
        self.assertEqual(messages[-1][2:5], (3, 1, False))
        starts, ends = zip(*(self.times(n) for n in (12, 13, 14)))
        self.assertLess(max(starts), min(ends))                          # they ran side by side
        self.assertGreaterEqual(min(starts), self.times(11)[0])          # the first one went ahead
        bars = [m[1] / m[2] for m in messages if m[0] == 'step_all']
        self.assertTrue(bars and all(0 <= share <= 1 for share in bars))

    def test_one_after_another_reports_as_before(self):
        messages = self.run_with(1, Runner(self.app), self.jobs([11, 12], sleep=0.1))
        self.assertLessEqual(self.times(11)[1], self.times(12)[0])
        kinds = [m[0] for m in messages]
        self.assertEqual((kinds.count('build_start'), kinds.count('build_timed'), kinds.count('step_all')), (2, 2, 0))

    def test_stop_ends_every_running_face_and_starts_no_more(self):
        runner = Runner(self.app)
        stopper = threading.Timer(2.0, runner.stop)
        stopper.start()
        self.addCleanup(stopper.cancel)
        started = time.time()
        messages = self.run_with(3, runner, self.jobs(range(21, 29), sleep=30))
        self.assertLess(time.time() - started, 15)
        self.assertEqual(messages[-1][2:5], (0, 0, True))
        self.assertFalse(runner.procs)

    def test_pause_lets_running_faces_finish_and_holds_the_rest(self):
        runner = Runner(self.app)
        runner.gate.toggle()
        resume = threading.Timer(1.5, runner.gate.open)
        resume.start()
        self.addCleanup(resume.cancel)
        started = time.time()
        messages = self.run_with(3, runner, self.jobs([11, 12], sleep=0.1))
        self.assertGreaterEqual(self.times(11)[0] - started, 1.4)
        self.assertEqual(messages[-1][2:5], (2, 0, False))


if __name__ == '__main__':
    unittest.main()
