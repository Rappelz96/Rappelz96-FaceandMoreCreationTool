import unittest

import numpy as np

from faceforge import sculpt


class MaskTests(unittest.TestCase):
    def stroke(self, frozen):
        return dict(radius=0.02, falloff=0.5, frozen=frozen)

    def test_frozen_sphere_blocks_weight(self):
        pos = np.array([[0.0, 0, 0], [0.01, 0, 0], [0.019, 0, 0]])
        free = sculpt.Sculptor._weights(self.stroke([]), pos, np.zeros(3))
        held = sculpt.Sculptor._weights(self.stroke([(np.array([0.0, 0, 0]), 0.012)]), pos, np.zeros(3))
        self.assertTrue(np.all(held <= free + 1e-12))
        self.assertEqual(held[0], 0)                 # inside 70 % of the sphere: untouched
        self.assertLess(held[1], free[1])            # 0.01 is past 70 % of the sphere: only partly held back
        self.assertGreater(held[1], 0)
        self.assertAlmostEqual(held[2], free[2], places=9)      # outside the sphere: unchanged

    def test_freeze_unfreeze_symmetry(self):
        s = sculpt.Sculptor.__new__(sculpt.Sculptor)
        s.frozen = []
        s.freeze(np.array([0.03, 0.1, 0.1]), 0.01, symmetry=True)
        self.assertEqual(len(s.frozen), 2)
        self.assertAlmostEqual(float(s.frozen[1][0][0]), -0.03)
        self.assertEqual(s.unfreeze(np.array([0.03, 0.1, 0.1]), 0.005, symmetry=True), 2)
        self.assertEqual(s.frozen, [])
        s.freeze(np.zeros(3), 0.01)
        self.assertEqual(s.unfreeze(np.array([0.5, 0, 0]), 0.01), 0)       # far away: stays


if __name__ == '__main__':
    unittest.main()
