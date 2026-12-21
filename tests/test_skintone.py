import unittest

import numpy as np

from faceforge.reshape import expression_strength
from faceforge.skintone import blotchiness, even_skin_tone


REF = {'nose': (0.5, 0.5), 'chin': (0.5, 0.8), 'right': (0.2, 0.5), 'left': (0.8, 0.5), 'top': (0.5, 0.1),
       'brow_r': (0.38, 0.35), 'brow_l': (0.62, 0.35)}


def landmarks(gap=0.0, width=0.30):
    L = np.zeros((478, 3))
    L[234] = (0.0, 0.5, 0); L[454] = (1.0, 0.5, 0)
    L[61] = (0.5 - width / 2, 0.75, 0); L[291] = (0.5 + width / 2, 0.75, 0)
    L[13] = (0.5, 0.75 - gap * width / 2, 0); L[14] = (0.5, 0.75 + gap * width / 2, 0)
    return L


class ExpressionTests(unittest.TestCase):
    def test_closed_neutral_mouth_is_not_an_expression(self):
        self.assertEqual(expression_strength(landmarks()), 0.0)

    def test_open_wide_mouth_is_a_strong_expression(self):
        self.assertGreater(expression_strength(landmarks(gap=0.22, width=0.5)), 0.9)

    def test_in_between(self):
        value = expression_strength(landmarks(gap=0.1, width=0.30))
        self.assertTrue(0.0 < value < 1.0)


class SkinToneTests(unittest.TestCase):
    def test_flat_input_is_returned_unchanged(self):
        flat = np.zeros((64, 64, 4), np.uint8)
        flat[...] = (210, 160, 140, 255)
        out, info = even_skin_tone(flat, REF)
        self.assertTrue(np.array_equal(out, flat))
        self.assertEqual(info['changed'], 0.0)


if __name__ == '__main__':
    unittest.main()
