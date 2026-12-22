import unittest

import numpy as np

from faceforge import likeness


class LikenessTests(unittest.TestCase):
    def landmarks(self):
        L = np.zeros((478, 3))
        L[likeness.SIDES[0]] = (300, 200, 0)
        L[likeness.SIDES[1]] = (100, 200, 0)
        for i in likeness.BROW:
            L[i] = (200, 150, 0)
        L[10] = (200, 20, 0)
        L[152] = (200, 380, 0)
        return L

    def test_crop_is_grey_square(self):
        image = np.random.default_rng(0).integers(0, 255, (480, 400, 3), np.uint8)
        crop = likeness.face_crop(image, self.landmarks())
        self.assertEqual(crop.size, (224, 224))
        arr = np.asarray(crop)
        self.assertTrue((arr[..., 0] == arr[..., 1]).all())          # colour is dropped

    def test_identical_vectors(self):
        v = np.array([3.0, 4.0]) / 5
        self.assertAlmostEqual(likeness.likeness(v, v), 1.0)

    @unittest.skipUnless(likeness.available(), 'DINOv2 model not present')
    def test_same_picture_scores_highest(self):
        rng = np.random.default_rng(1)
        a = rng.integers(0, 255, (480, 400, 3), np.uint8)
        b = rng.integers(0, 255, (480, 400, 3), np.uint8)
        va, vb = likeness.vector(a, self.landmarks()), likeness.vector(b, self.landmarks())
        self.assertGreater(likeness.likeness(va, va), likeness.likeness(va, vb))


if __name__ == '__main__':
    unittest.main()
