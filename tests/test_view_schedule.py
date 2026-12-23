import unittest

from faceforge import view_schedule as vs


class ScheduleTests(unittest.TestCase):
    def test_graphics_card_keeps_a_small_window_and_caps_a_large_one(self):
        s = vs.ViewSchedule()
        self.assertEqual(s.drag_size(500, True, 'best', 384), 500)
        self.assertEqual(s.drag_size(1600, True, 'fast', 256), vs.CARD_DRAG['fast'])

    def test_slow_processor_gets_a_smaller_picture(self):
        s = vs.ViewSchedule()
        for _ in range(5):
            s.measured(False, True, 384, 0.6)
        size = s.drag_size(1000, False, 'best', 384)
        self.assertLess(size, 384)
        self.assertGreaterEqual(size, vs.CPU_DRAG_MIN)

    def test_sharp_picture_is_skipped_only_when_it_would_be_slow(self):
        s = vs.ViewSchedule()
        for _ in range(5):
            s.measured(False, False, 512, 0.5)
        self.assertFalse(s.allows_sharp(False, 1600))
        self.assertTrue(s.allows_sharp(False, 512))


if __name__ == '__main__':
    unittest.main()
