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


class BrowTests(unittest.TestCase):
    def test_pale_brows_get_darker_skin_stays(self):
        ref = _ref_uv()
        tex = np.full((256, 256, 4), (150, 105, 90, 255), np.uint8)
        u, v = ref['brow_r']
        y, x = int((v + 0.02) * 256), int(u * 256)
        tex[y - 2:y + 3, x - 12:x + 13, :3] = (120, 80, 68)             # a pale brow stripe
        out, extra = skintone.deepen_brows(tex, ref)
        self.assertGreater(extra, 0.1)
        self.assertLess(int(out[y, x, :3].sum()), int(tex[y, x, :3].sum()))
        self.assertTrue((out[10, 10] == tex[10, 10]).all())
        flat = np.full((256, 256, 4), (150, 105, 90, 255), np.uint8)
        same, none = skintone.deepen_brows(flat, ref)
        self.assertEqual(none, 0.0)
        self.assertTrue((same == flat).all())


class GlossTests(unittest.TestCase):
    def test_strong_temple_difference_is_levelled_even_gloss_stays(self):
        ref = _ref_uv()
        srm = np.zeros((512, 512, 4), np.float32)
        srm[..., :3] = (160, 170, 0)
        same, levelled = skintone.level_gloss(srm, ref)
        self.assertFalse(levelled)
        self.assertTrue((same == srm).all())
        srm[:60, 150:360, :3] = (50, 225, 0)                 # forehead edge as on the base head 203218
        srm[60:180, 40:130, :3] = (90, 206, 0)
        out, levelled = skintone.level_gloss(srm, ref)
        self.assertTrue(levelled)
        self.assertEqual(float(np.ptp(out[..., :3].reshape(-1, 3), axis=0).max()), 0.0)


if __name__ == '__main__':
    unittest.main()
