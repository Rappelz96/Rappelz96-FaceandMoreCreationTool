import unittest

from faceforge.eta import Eta, format_duration


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class EtaTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_duration(0), '00:00')
        self.assertEqual(format_duration(75), '01:15')
        self.assertEqual(format_duration(3725), '1:02:05')
        self.assertEqual(format_duration(-5), '00:00')

    def test_unknown_at_the_start(self):
        clock = Clock()
        eta = Eta(clock)
        self.assertIsNone(eta.update(0, 10))
        clock.now += 1
        self.assertIsNone(eta.update(1, 10))       # under MIN_SECONDS
        self.assertEqual(eta.text('{time}'), '')

    def test_linear_progress(self):
        clock = Clock()
        eta = Eta(clock)
        eta.update(0, 4)
        clock.now += 10
        self.assertAlmostEqual(eta.update(1, 4), 30.0)   # 10 s per quarter
        clock.now += 10
        self.assertAlmostEqual(eta.update(2, 4), 20.0, delta=1.0)

    def test_counts_down_between_updates(self):
        clock = Clock()
        eta = Eta(clock)
        eta.update(0, 2)
        clock.now += 10
        eta.update(1, 2)
        clock.now += 4
        self.assertAlmostEqual(eta.remaining(), 6.0)
        clock.now += 100
        self.assertEqual(eta.remaining(), 0.0)

    def test_done_and_bad_total(self):
        clock = Clock()
        eta = Eta(clock)
        self.assertIsNone(eta.update(1, 0))
        self.assertEqual(eta.update(5, 5), 0.0)
        self.assertEqual(eta.text('Rest {time}'), 'Rest 00:00')

    def test_resumed_run_is_not_read_as_fast(self):
        clock = Clock()
        eta = Eta(clock)
        eta.update(600, 1000)              # saved index: starts at 60 %
        clock.now += 10
        self.assertAlmostEqual(eta.update(700, 1000), 30.0)   # 100 faces per 10 s

    def test_reset(self):
        clock = Clock()
        eta = Eta(clock)
        eta.update(0, 2)
        clock.now += 10
        eta.update(1, 2)
        eta.reset()
        self.assertIsNone(eta.remaining())


if __name__ == '__main__':
    unittest.main()
