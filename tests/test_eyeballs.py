import unittest

import numpy as np

from faceforge import eyeballs


class EyeballTests(unittest.TestCase):
    def test_cap_geometry(self):
        pos, nrm, uv, faces = eyeballs.sphere_cap((0.0, 1.7, 0.14))
        self.assertEqual(len(pos), len(nrm), len(uv))
        self.assertTrue(faces.min() >= 0 and faces.max() < len(pos))
        self.assertLess(abs(float(np.linalg.norm(pos - (0.0, 1.7, 0.14), axis=1).mean()) - eyeballs.RADIUS), 1e-9)
        self.assertGreater(float(pos[:, 2].max()), 0.14)             # the cap faces +Z (front)
        self.assertTrue(((uv >= 0) & (uv <= 1)).all())

    def test_texture_has_iris_pupil_and_sclera(self):
        tex = eyeballs.texture((112, 78, 48))
        self.assertEqual(tex.shape, (256, 256, 4))
        centre, rim = tex[128, 128, :3], tex[128, 250, :3]
        self.assertLess(float(centre.max()), 60)                      # pupil
        self.assertGreater(float(rim.min()), 120)                     # sclera
        iris = tex[128, 128 + 85, :3]                                 # inside the iris, next to the limbus
        self.assertGreater(float(iris[0]), float(iris[2]))            # brown, not blue
        self.assertIs(eyeballs.texture((112, 78, 48)), tex)           # cached


    def test_lid_centres_use_both_eyes_and_skip_collapsed_lines(self):
        from types import SimpleNamespace
        def head(points):
            return SimpleNamespace(parts=[SimpleNamespace(material='eyeline_SG', pos=np.asarray(points, float))])
        ring = lambda cx: [(cx + 0.012 * np.cos(a), 1.70 + 0.003 * np.sin(a), 0.15) for a in np.linspace(0, 6.2, 12)]
        found = eyeballs.lid_centres(head(ring(-0.03) + ring(0.03)))
        self.assertAlmostEqual(found['right'][0], -0.03, places=2)
        self.assertAlmostEqual(found['left'][0], 0.03, places=2)
        self.assertEqual(eyeballs.lid_centres(head([(0.03, 1.7, 0.1)] * 30)), {})


if __name__ == '__main__':
    unittest.main()
