import unittest
import numpy as np
from PIL import Image
from faceforge import photo_overlay as po


def landmarks(tilt_px=0):
    L = np.zeros((478, 3))
    L[:, 0], L[:, 1] = 200, 250
    for k, i in enumerate(po.FACE_OVAL):
        a = 2 * np.pi * k / len(po.FACE_OVAL)
        L[i, :2] = (200 + 120 * np.cos(a), 250 + 160 * np.sin(a))
    for i, xy in ((10, (200, 90)), (9, (200, 190)), (2, (200, 280)), (152, (200, 410))):
        L[i, :2] = xy
    L[468:473, :2] = (150, 220)
    L[473:478, :2] = (250, 220 + tilt_px)
    return L


class PhotoOverlayTests(unittest.TestCase):
    def test_draws_without_changing_size_or_source(self):
        src = Image.new('RGB', (400, 500), (90, 90, 90))
        out = po.draw_guides(src, landmarks())
        self.assertEqual(out.size, src.size)
        self.assertEqual(src.getpixel((10, 10)), (90, 90, 90))
        self.assertNotEqual(np.asarray(out).tobytes(), np.asarray(src).tobytes())

    def test_tilt(self):
        self.assertAlmostEqual(po.tilt_degrees(landmarks(0)), 0.0, places=6)
        self.assertAlmostEqual(po.tilt_degrees(landmarks(100)), np.degrees(np.arctan2(100, 100)), places=6)

    def test_extend_stays_inside(self):
        (x0, y0), (x1, y1) = po._extend((100, 100), (200, 100), 400, 300)
        self.assertEqual((round(x0), round(x1), round(y0), round(y1)), (0, 400, 100, 100))

    def test_no_iris_is_safe(self):
        L = landmarks()[:468]
        self.assertIsNone(po.tilt_degrees(L))
        po.draw_guides(Image.new('RGB', (400, 500)), L)


if __name__ == '__main__':
    unittest.main()
