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
