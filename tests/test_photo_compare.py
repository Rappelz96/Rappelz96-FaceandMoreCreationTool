import unittest

import numpy as np
from PIL import Image

from faceforge import photo_compare as pc


def fake_landmarks(scale=1.0, shift=(0.0, 0.0), turn=0.0):
    rng = np.random.default_rng(1)
    base = rng.uniform(100, 400, (478, 3))
    c, s = np.cos(turn), np.sin(turn)
    out = base.copy()
    out[:, :2] = (base[:, :2] @ np.array([[c, -s], [s, c]]).T) * scale + shift
    return base, out


class CompareMathTests(unittest.TestCase):
    def test_fit_matrix_recovers_a_similarity(self):
        a, b = fake_landmarks(scale=1.4, shift=(30, -12), turn=0.2)
        m = pc.fit_matrix(a, b)
        moved = a[:, :2] @ m[:, :2].T + m[:, 2]
        self.assertLess(float(np.abs(moved - b[:, :2]).max()), 0.5)

    def test_no_difference_for_the_same_face_at_another_size(self):
        a, b = fake_landmarks(scale=0.7, shift=(5, 9))
        for value in pc.differences(a, b).values():
            self.assertAlmostEqual(value, 0.0, places=6)

    def test_wider_nose_shows_as_positive(self):
        a, b = fake_landmarks()
        a[129, :2], a[358, :2] = (200, 300), (260, 300)          # a nose 60 px wide ...
        b = a.copy()
        b[129, 0] -= 12                                           # ... that is 24 px wider in the render
        b[358, 0] += 12
        d = pc.differences(a, b)
        self.assertGreater(d['nose'], 3.0)
        self.assertAlmostEqual(d['mouth'], 0.0, places=6)

    def test_blend_ends_and_mask(self):
        photo = Image.new('RGB', (8, 8), (10, 20, 30))
        warped = np.full((8, 8, 3), 200, np.uint8)
        mask = np.zeros((8, 8), np.float32)
        mask[:, 4:] = 1.0
        none = np.asarray(pc.blend(photo, warped, mask, 0.0))
        full = np.asarray(pc.blend(photo, warped, mask, 1.0))
        self.assertTrue((none == (10, 20, 30)).all())
        self.assertTrue((full[:, 4:] == 200).all() and (full[:, :4] == (10, 20, 30)).all())

    def test_crop_square_is_square_and_shifts_landmarks(self):
        L = np.zeros((478, 3))
        L[:, 0] = np.linspace(100, 200, 478)
        L[:, 1] = np.linspace(80, 220, 478)
        out, shifted, box = pc.crop_square(Image.new('RGB', (400, 400)), L)
        self.assertEqual(out.width, out.height)
        self.assertAlmostEqual(shifted[0, 0], 100 - box[0])

    def test_missing_photo_is_a_compare_error(self):
        with self.assertRaises(pc.CompareError):
            pc.load_photo('does-not-exist.jpg')


if __name__ == '__main__':
    unittest.main()
