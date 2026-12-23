import unittest

import numpy as np

from faceforge import hairmatch, measures


def landmarks():
    """Just enough of the 478 points: eyes level, nose bottom, face outline."""
    marks = np.full((478, 3), 128.0)
    marks[[33, 133], :2] = (100, 110)
    marks[[362, 263], :2] = (156, 110)
    marks[2, :2] = (128, 150)
    angle = np.linspace(0, 2 * np.pi, len(measures.OVAL), endpoint=False)
    marks[list(measures.OVAL), 0] = 128 + 60 * np.cos(angle)
    marks[list(measures.OVAL), 1] = 125 + 75 * np.sin(angle)
    return marks


class HangingHairTest(unittest.TestCase):
    def share(self, alpha, seg=None):
        seg = np.zeros((256, 256), np.uint8) if seg is None else seg
        return hairmatch.hanging_hair(seg, landmarks(), alpha, landmarks())

    def test_braid_beside_the_jaw_is_found(self):
        alpha = np.zeros((256, 256))
        alpha[150:220, 30:50] = 1
        self.assertGreater(self.share(alpha), hairmatch.HANGING_LIMIT)

    def test_beard_along_the_jaw_is_not_hanging(self):
        alpha = np.zeros((256, 256))
        alpha[185:230, 100:156] = 1
        self.assertEqual(self.share(alpha), 0.0)

    def test_hair_on_top_is_not_hanging(self):
        alpha = np.zeros((256, 256))
        alpha[20:80, 60:200] = 1
        self.assertEqual(self.share(alpha), 0.0)

    def test_long_hair_of_the_photo_is_allowed(self):
        alpha = np.zeros((256, 256))
        alpha[150:220, 30:50] = 1
        seg = np.zeros((256, 256), np.uint8)
        seg[140:230, 25:55] = hairmatch.HAIR_CLASS
        self.assertEqual(self.share(alpha, seg), 0.0)


if __name__ == '__main__':
    unittest.main()
