import unittest

import numpy as np

from faceforge import exports


class CleanEdgesTests(unittest.TestCase):
    def test_background_coloured_edge_is_recoloured_and_mask_shrinks(self):
        photo = np.zeros((40, 40, 3), np.uint8)
        photo[...] = (120, 60, 40)                      # skin
        alpha = np.zeros((40, 40), np.uint8)
        alpha[8:32, 8:32] = 255
        photo[8, 8:32] = (200, 200, 220)                # light halo from the old background on the edge row
        out, new_alpha = exports.clean_edges(photo, alpha)
        self.assertEqual(new_alpha[8, 20], 0)           # edge row removed
        self.assertEqual(new_alpha[20, 20], 255)        # inside untouched
        self.assertEqual(tuple(out[9, 20]), (120, 60, 40))
        self.assertEqual(tuple(out[20, 20]), (120, 60, 40))

    def test_empty_mask_does_not_crash(self):
        out, a = exports.clean_edges(np.zeros((10, 10, 3), np.uint8), np.zeros((10, 10), np.uint8))
        self.assertEqual(int(a.sum()), 0)


if __name__ == '__main__':
    unittest.main()
