import unittest

import numpy as np

from tools.touchup import fix_speckles, speckle_mask


class SpeckleTests(unittest.TestCase):
    def test_turquoise_is_found_and_skin_is_not(self):
        skin = np.zeros((16, 16, 4), np.uint8)
        skin[...] = (205, 150, 125, 255)
        self.assertFalse(speckle_mask(skin).any())
        skin[8, 8, :3] = (90, 200, 190)
        self.assertEqual(int(speckle_mask(skin).sum()), 1)

    def test_fix_replaces_only_the_fault_and_keeps_alpha(self):
        skin = np.zeros((16, 16, 4), np.uint8)
        skin[...] = (205, 150, 125, 255)
        skin[8, 8, :3] = (90, 200, 190)
        fixed = fix_speckles(skin)
        self.assertFalse(speckle_mask(fixed).any())
        self.assertTrue((fixed[..., 3] == 255).all())
        self.assertLess(abs(int(fixed[8, 8, 0]) - 205), 10)


if __name__ == '__main__':
    unittest.main()
