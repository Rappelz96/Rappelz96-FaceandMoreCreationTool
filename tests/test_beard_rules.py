import unittest

import numpy as np

from faceforge import hairmatch
from tools.photo2face import beard_options, drop_beard


class BeardRuleTests(unittest.TestCase):
    def test_goatee_only_drops_the_donor_beard(self):
        self.assertTrue(drop_beard({'beard': 0.5, 'full_beard': False}, 'auto'))
        self.assertFalse(drop_beard({'beard': 0.5, 'full_beard': True}, 'auto'))
        self.assertEqual(beard_options({'beard': 0.5, 'full_beard': False}, 'auto'),
                         {'no_beard': True, 'connected_beard': True})

    def test_explicit_choice_wins(self):
        self.assertFalse(drop_beard({'beard': 0.0, 'full_beard': False}, 'yes'))
        self.assertTrue(drop_beard({'beard': 0.9, 'full_beard': True}, 'no'))

    def test_long_light_hair_is_not_darkened(self):
        feats = {'colour': [119, 93, 80], 'skin': [197, 152, 149], 'top': 0.53}
        long_hair = hairmatch.texture_target(feats, (197, 152, 149))
        crop = hairmatch.texture_target(dict(feats, top=0.3), (197, 152, 149))
        np.testing.assert_allclose(long_hair, [119, 93, 80])
        self.assertLess(crop.sum(), long_hair.sum())


if __name__ == '__main__':
    unittest.main()
