import unittest

import numpy as np

from faceforge import measures


class MeasureTests(unittest.TestCase):
    def marks(self):
        L = np.zeros((478, 3))
        for ids, pts in (((50, 101, 117), ((20, 60), (40, 60), (30, 80))), ((280, 330, 346), ((60, 60), (80, 60), (70, 80))),
                         ((9, 107, 336), ((40, 10), (60, 10), (50, 30)))):
            for i, p in zip(ids, pts):
                L[i, :2] = p
        for ring, c in zip(measures.IRIS, ((35, 45), (65, 45))):
            L[ring[0], :2] = c
            for k, (dx, dy) in zip(ring[1:], ((6, 0), (-6, 0), (0, 6), (0, -6))):
                L[k, :2] = (c[0] + dx, c[1] + dy)
        return L

    def test_same_picture_zero_distance(self):
        img = np.full((100, 100, 3), (190, 140, 120), np.uint8)
        out = measures.compare(img, self.marks(), img, self.marks())
        self.assertEqual(out['skin'], 0.0)
        self.assertEqual(out['iris'], 0.0)

    def test_darker_skin_is_further(self):
        a = np.full((100, 100, 3), (190, 140, 120), np.uint8)
        b = np.full((100, 100, 3), (120, 80, 60), np.uint8)
        c = np.full((100, 100, 3), (185, 138, 118), np.uint8)
        far = measures.compare(a, self.marks(), b, self.marks())['skin']
        near = measures.compare(a, self.marks(), c, self.marks())['skin']
        self.assertGreater(far, near)
        self.assertGreater(far, 15)

    def test_summary_and_grades(self):
        self.assertEqual(measures.grade(None, 5, 10), '?')
        self.assertEqual(measures.grade(3, 5, 10), 'gut')
        self.assertEqual(measures.grade(30, 5, 10), 'weit')
        text = measures.summary({'skin': 4.0, 'hair': None, 'iris': 25.0}, 0.75)
        self.assertIn('Gesamteindruck 0.75', text)
        self.assertIn('Haut gut', text)
        self.assertIn('Haar ?', text)
        self.assertIn('Iris weit', text)


if __name__ == '__main__':
    unittest.main()


class SmoothSkinTests(unittest.TestCase):
    def test_off_changes_nothing_and_smooths_patches(self):
        import json
        from pathlib import Path
        from faceforge import skintone
        index = Path(__file__).resolve().parent.parent / 'cache' / 'hair_index.json'
        if not index.is_file():
            self.skipTest('no hair index')
        ref = json.load(open(index, encoding='utf-8'))['ref_uv']
        rng = np.random.default_rng(0)
        tex = np.full((256, 256, 4), (150, 110, 95, 255), np.uint8)
        tex[..., :3] = np.clip(tex[..., :3].astype(int) + (rng.normal(0, 14, (256, 256, 1)) * np.array([1.0, 0.6, 0.4])).astype(int), 0, 255)
        np.testing.assert_array_equal(skintone.smooth_skin(tex, ref, 0.0), tex)
        out = skintone.smooth_skin(tex, ref, 1.0)
        self.assertEqual(out.shape, tex.shape)
        self.assertTrue((out[..., 3] == 255).all())


class EyeRingTests(unittest.TestCase):
    def test_dark_red_patch_in_ring_is_calmed(self):
        import json
        from pathlib import Path
        from faceforge import skintone
        index = Path(__file__).resolve().parent.parent / 'cache' / 'hair_index.json'
        if not index.is_file():
            self.skipTest('no hair index')
        ref = json.load(open(index, encoding='utf-8'))['ref_uv']
        tex = np.full((512, 512, 4), (140, 100, 85, 255), np.uint8)
        u, v = ref['brow_r']
        cx, cy = int(u * 512), int((v + 0.0) * 512)   # above the lid gap, inside the ring
        tex[cy - 18:cy + 18, cx - 18:cx + 18, :3] = (95, 45, 40)            # a dark red blotch round the eye
        np.testing.assert_array_equal(skintone.calm_eye_rings(tex, ref, 0.0)[0], tex)
        out, info = skintone.calm_eye_rings(tex, ref, 1.0)
        before = np.abs(tex[cy, cx, :3].astype(int) - (140, 100, 85)).sum()
        after = np.abs(out[cy, cx, :3].astype(int) - (140, 100, 85)).sum()
        self.assertLess(after, before)                                        # closer to the skin around it
        self.assertTrue((out[..., 3] == 255).all())
        self.assertGreater(info['changed'], 1.0)


class FitAndBrowTests(unittest.TestCase):
    def _ref(self):
        import json
        from pathlib import Path
        index = Path(__file__).resolve().parent.parent / 'cache' / 'hair_index.json'
        if not index.is_file():
            self.skipTest('no hair index')
        return json.load(open(index, encoding='utf-8'))['ref_uv']

    def test_shift_skin_moves_lightness_and_keeps_alpha(self):
        from faceforge import skin_fit
        ref = self._ref()
        tex = np.full((128, 128, 4), (150, 110, 95, 200), np.uint8)
        out = skin_fit.shift_skin(tex, (8.0, 0.0, 0.0), ref)
        self.assertGreater(float(out[..., :3].mean()), float(tex[..., :3].mean()))
        self.assertTrue((out[..., 3] == 200).all())

    def test_soften_brows_lifts_dark_brow_pixels_only(self):
        from faceforge import skintone
        ref = self._ref()
        tex = np.full((512, 512, 4), (190, 150, 130, 255), np.uint8)
        u, v = ref['brow_r']
        cx, cy = int(u * 512), int((v + skintone.BROW_BOX[2]) * 512)
        tex[cy - 4:cy + 4, cx - 12:cx + 12, :3] = (40, 25, 20)
        np.testing.assert_array_equal(skintone.soften_brows(tex, ref, 0.0), tex)
        out = skintone.soften_brows(tex, ref, 0.8)
        self.assertGreater(int(out[cy, cx, :3].sum()), int(tex[cy, cx, :3].sum()) + 60)
        self.assertEqual(tuple(out[5, 5]), tuple(tex[5, 5]))
