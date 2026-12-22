import os
import unittest

import numpy as np

from faceforge import uv_map


class P:
    def __init__(self, name, uv, faces, texture='t'):
        self.name, self.uv, self.faces, self.texture = name, np.array(uv, float), np.array(faces), texture


class H:
    def __init__(self, parts):
        self.parts = parts


class UvMapTests(unittest.TestCase):
    def test_segments_unique_and_scaled(self):
        p = P('a', [[0, 0], [1, 0], [0, 1], [1, 1]], [[0, 1, 2], [1, 3, 2]])
        s = uv_map.segments(p, (100, 50))
        self.assertEqual(len(s), 5)                     # shared edge counted once
        self.assertAlmostEqual(float(s[:, :, 0].max()), 100)
        self.assertAlmostEqual(float(s[:, :, 1].max()), 50)

    def test_overlay_and_usage(self):
        h = H([P('a', [[0.1, 0.1], [0.9, 0.1], [0.1, 0.9]], [[0, 1, 2]]), P('b', [[0, 0], [1, 0], [0, 1]], [[0, 1, 2]], 'other')])
        img = uv_map.overlay(h, 't', (64, 64), highlight='a')
        self.assertEqual(img.size, (64, 64))
        self.assertGreater(int(np.asarray(img)[..., 3].sum()), 0)
        u = uv_map.usage(h, 't')
        self.assertEqual(len(u), 1)
        self.assertAlmostEqual(u[0][2], 0.32, places=3)
        self.assertEqual(u[0][3], 100.0)

    def test_real_face(self):
        d = os.path.join('D:\\', 'Spiele', 'SP Football Life 2027', 'SiderAddons', 'livecpk', 'FaceForge', 'Asset', 'model',
                         'character', 'face', 'real')
        if not os.path.isdir(d) or not os.listdir(d):
            self.skipTest('no real face folder')
        from faceforge.head import Head
        head = Head(os.path.join(d, sorted(os.listdir(d))[0]))
        u = uv_map.usage(head, 'face_bsm_alp')
        self.assertTrue(u)
        self.assertTrue(all(0 <= x[3] <= 100 for x in u))


if __name__ == '__main__':
    unittest.main()
