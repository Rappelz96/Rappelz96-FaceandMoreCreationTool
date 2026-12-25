"""Fitting the head to a photo leaves both eyes at the same place (the game draws the eyeballs itself)."""
import unittest

import numpy as np

from faceforge.reshape import EYE_HALF, calm_eyes

CENTRES = {'right': (-0.0305, 1.70, 0.149), 'left': (0.0305, 1.70, 0.149)}


def turned(points):
    """What a slightly turned head in the photo asks for: one side further back, lower and further out."""
    side = np.clip(points[:, 0] / 0.0305, -1, 1)
    return np.stack([0.002 + 0.001 * side, -0.001 * side, -0.002 * side], 1)


class CalmEyesTest(unittest.TestCase):
    def test_both_eyes_end_up_mirrored(self):
        eyes = np.array([CENTRES['right'], CENTRES['left']])
        right, left = eyes + calm_eyes(turned, CENTRES)(eyes)
        np.testing.assert_allclose(left, right * [-1, 1, 1], atol=1e-9)
        self.assertLess(abs(left[0] - EYE_HALF), 0.001)

    def test_the_rest_of_the_head_follows_the_photo(self):
        far = np.array([[0.0, 1.60, 0.10], [0.07, 1.70, 0.05]])
        np.testing.assert_allclose(calm_eyes(turned, CENTRES)(far), turned(far), atol=1e-9)

    def test_without_both_eyes_nothing_changes(self):
        self.assertIs(calm_eyes(turned, {}), turned)


if __name__ == '__main__':
    unittest.main()
