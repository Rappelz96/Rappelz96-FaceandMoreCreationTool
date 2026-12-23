import unittest
from unittest import mock

import numpy as np

from faceforge import photocheck


def landmarks(mouth_gap):
    L = np.zeros((478, 3))
    for i, xy in {234: (100, 200), 454: (300, 200), 1: (200, 220), 10: (200, 80), 152: (200, 340), 33: (150, 170),
                  263: (250, 170), 61: (170, 270), 291: (230, 270), 13: (200, 270), 14: (200, 270 + mouth_gap)}.items():
        L[i, :2] = xy
    return L


class ExpressionTests(unittest.TestCase):
    def reasons(self, gap):
        picture = np.full((400, 400, 3), 120, np.uint8)
        with mock.patch.object(photocheck, 'detect', return_value=landmarks(gap)):
            return [key for key, _ in photocheck.check(picture)[1]]

    def test_open_mouth_is_reported_and_closed_mouth_is_not(self):
        self.assertIn('expression', self.reasons(14))
        self.assertNotIn('expression', self.reasons(0))


if __name__ == '__main__':
    unittest.main()
