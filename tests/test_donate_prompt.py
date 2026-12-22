import unittest

from faceforge import donate_prompt as dp
from faceforge.settings import DEFAULTS


class DonatePromptTests(unittest.TestCase):
    def test_not_on_the_first_starts_then_at_the_fifth(self):
        cfg = dict(DEFAULTS)
        shown = []
        for launch in range(1, 8):
            dp.count_launch(cfg)
            shown.append(dp.should_show(cfg))
        self.assertEqual(shown, [False, False, False, False, True, True, True])

    def test_later_waits_ten_starts_support_waits_forty(self):
        cfg = dict(DEFAULTS, donate_launches=5)
        dp.answer(cfg, 'later')
        self.assertEqual(cfg['donate_next'], 15)
        self.assertFalse(dp.should_show(cfg))
        cfg['donate_launches'] = 15
        self.assertTrue(dp.should_show(cfg))
        dp.answer(cfg, 'support')
        self.assertEqual(cfg['donate_next'], 55)

    def test_never_switches_it_off_for_good(self):
        cfg = dict(DEFAULTS, donate_launches=5)
        dp.answer(cfg, 'later', never=True)
        cfg['donate_launches'] = 500
        self.assertFalse(dp.should_show(cfg))

    def test_defaults_and_bad_values(self):
        self.assertTrue(DEFAULTS['donate_prompt'])
        self.assertFalse(dp.should_show({}))
        cfg = {'donate_launches': None, 'donate_next': None}
        self.assertEqual(dp.count_launch(cfg), 1)
        self.assertFalse(dp.should_show(cfg))


if __name__ == '__main__':
    unittest.main()
