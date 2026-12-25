import tempfile
import unittest
from pathlib import Path

from faceforge.build_clock import BuildClock, kind, RunClock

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


class RunClockTest(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.run_of = lambda faces, workers, expected: RunClock('hair', faces, workers, expected, lambda: self.now)

    def test_waiting_faces_are_spread_over_the_places(self):
        run = self.run_of(8, 4, 100)
        self.assertEqual(run.remaining(), 200)          # two rounds of four
        for face in range(4):
            run.start(face)
        self.now = 60
        self.assertEqual(run.remaining(), 140)

    def test_the_faces_of_this_run_replace_what_was_learned(self):
        run = self.run_of(3, 1, 100)
        run.start(1)
        self.now = 200
        run.finish(1, True)
        self.assertEqual(run.remaining(), 400)

    def test_failed_and_index_building_faces_do_not_count(self):
        run = self.run_of(4, 1, 100)
        run.start(1)
        run.spoil(1)
        self.now = 5000
        run.finish(1, True)
        run.start(2)
        self.now = 5001
        run.finish(2, False)
        self.assertEqual(run.mean(), 0.0)
        self.assertEqual(run.remaining(), 200)

    def test_a_face_that_takes_longer_never_shows_zero(self):
        run = self.run_of(1, 1, 100)
        run.start(1)
        self.now = 500
        self.assertEqual(run.remaining(), 10)

    def test_the_learned_time_per_face_is_remembered(self):
        with tempfile.TemporaryDirectory() as tmp:
            clock = BuildClock(Path(tmp) / 't.json')
            clock.learn('hair+render', 4, 150)
            again = BuildClock(Path(tmp) / 't.json')
            self.assertEqual(again.face('hair+render', 4), 150)
            self.assertEqual(again.face('hair+render', 1), 124)       # nothing learned: the measured default


if __name__ == '__main__':
    unittest.main()
