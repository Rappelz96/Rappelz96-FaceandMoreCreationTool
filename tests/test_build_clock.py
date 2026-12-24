import tempfile
import unittest
from pathlib import Path

from faceforge.build_clock import BuildClock, kind

CMD = ['python', 'tools/photo2face.py', '--hair', 'auto']


class Clock(unittest.TestCase):
    def test_learns_the_step_times(self):
        now = [0.0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'times.json'
            clock = BuildClock(path, lambda: now[0])
            clock.start(CMD)
            for now[0], step in ((0, 0), (2, 3), (90, 4)):
                clock.step(step)
            now[0] = 100
            clock.finish()
            again = BuildClock(path, lambda: now[0])
            again.start(CMD)
            now[0] = 102
            share, left = again.step(3)
            self.assertAlmostEqual(left, 98, delta=1)
            now[0] = 190
            self.assertAlmostEqual(again.step(4)[1], 10, delta=1)

    def test_a_spoiled_build_is_not_learned(self):
        with tempfile.TemporaryDirectory() as tmp:
            clock = BuildClock(Path(tmp) / 't.json')
            clock.start(CMD)
            clock.spoil()
            clock.finish()
            self.assertFalse((Path(tmp) / 't.json').exists())

    def test_other_jobs_are_left_alone(self):
        self.assertIsNone(kind(['python', 'tools/touchup.py']))
        self.assertEqual(kind(CMD + ['--render-hair']), 'hair+render')

    def test_broken_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 't.json').write_text('[', 'utf-8')
            clock = BuildClock(Path(tmp) / 't.json')
            clock.start(CMD)
            self.assertEqual(clock.step(0)[0], 0.0)


if __name__ == '__main__':
    unittest.main()
