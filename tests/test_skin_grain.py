import unittest

import numpy as np

from faceforge import skintone


def _ref_uv():
    return {'nose': (0.5, 0.5), 'chin': (0.5, 0.72), 'right': (0.3, 0.45), 'left': (0.7, 0.45), 'top': (0.5, 0.2),
            'brow_r': (0.4, 0.4), 'brow_l': (0.6, 0.4)}


class SkinGrainTests(unittest.TestCase):
    def setUp(self):
        self.ref = _ref_uv()
        self.flat = np.full((256, 256, 4), (150, 105, 90, 255), np.uint8)

    def test_flat_skin_gets_grain_and_is_reproducible(self):
        a, added = skintone.add_skin_grain(self.flat, self.ref)
        b, _ = skintone.add_skin_grain(self.flat, self.ref)
        self.assertGreater(added, 0.5)
        self.assertTrue((a == b).all())
        self.assertGreater(float(a[..., :3].astype(float).std()), float(self.flat[..., :3].astype(float).std()))
        self.assertTrue((a[..., 3] == 255).all())

    def test_detailed_skin_stays(self):
        rng = np.random.default_rng(1)
        rough = self.flat.copy()
        rough[..., :3] = np.clip(rough[..., :3] + rng.normal(0, 14, rough.shape[:2] + (1,)), 0, 255).astype(np.uint8)
        out, added = skintone.add_skin_grain(rough, self.ref)
        self.assertEqual(added, 0.0)
        self.assertTrue((out == rough).all())


if __name__ == '__main__':
    unittest.main()
