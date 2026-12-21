import unittest

import numpy as np

from tools.photo2face import has_hair_band

DARK = {'colour': [70.0, 50.0, 40.0]}
BLOND = {'colour': [200.0, 170.0, 120.0]}


def tile(white=0):
    img = np.full((320, 320, 3), 128, np.uint8)
    img[40:60, 100:220] = (60, 45, 35)
    if white:
        img[50:50 + white, 110:210] = 245
    return img


class HairBandTests(unittest.TestCase):
    def test_plain_dark_hair_is_fine(self):
        self.assertFalse(has_hair_band(tile(), DARK))

    def test_white_streak_in_dark_hair_is_found(self):
        self.assertTrue(has_hair_band(tile(white=3), DARK))

    def test_blond_hair_may_be_bright(self):
        self.assertFalse(has_hair_band(tile(white=3), BLOND))


if __name__ == '__main__':
    unittest.main()
