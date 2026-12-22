import unittest
import numpy as np
from faceforge import geometry as g


class GeometryTests(unittest.TestCase):
    def cloud(self, x0=0.0):
        rng = np.random.default_rng(1)
        half = rng.normal(size=(400, 3)) * 0.05
        half[:, 0] = np.abs(half[:, 0]) + 0.01
        left = half.copy()
        right = half.copy()
        right[:, 0] = -right[:, 0]
        return np.vstack([left, right]) + [x0, 0, 0]

    def test_mirror_plane_found(self):
        x0, err = g.estimate_mirror_x(self.cloud(0.004), search=0.02, steps=81)
        self.assertAlmostEqual(x0, 0.004, delta=0.0006)
        self.assertLess(err, 0.02)  # sampling noise of the random cloud

    def test_mirror_twice_is_identity(self):
        p = self.cloud()[:50]
        self.assertTrue(np.allclose(g.mirror_points(g.mirror_points(p, 0.003), 0.003), p))

    def test_eye_symmetry_rule(self):
        rp, rr = (0.01, -0.002, 0.004), (-1.0, 2.0, 0.0)
        a = g.eye_asymmetry(rp, g.mirror_eye_position(rp), rr, g.mirror_eye_rotation(rr))
        self.assertTrue(np.allclose(a['position'], 0) and np.allclose(a['rotation_deg'], 0))

    def test_rotation_orthonormal(self):
        r = g.rotation_matrix(10, -20, 30)
        self.assertTrue(np.allclose(r @ r.T, np.eye(3)))
        self.assertAlmostEqual(np.linalg.det(r), 1.0)

    def test_pivot_stays_when_rotating_and_scaling(self):
        piv = (0.1, 1.6, 0.1)
        out = g.transform_about([piv], piv, scale=1.2, rotation=(5, 10, 15))
        self.assertTrue(np.allclose(out[0], piv))

    def test_translation_only_moves(self):
        out = g.transform_about([(0, 0, 0)], (0, 0, 0), translation=(1, 2, 3))
        self.assertTrue(np.allclose(out[0], (1, 2, 3)))

    def test_eye_offset_world_mapping(self):
        self.assertEqual(g.eye_offset_to_world((0.01, 0.02, 0.03)), (0.03, 0.01, -0.02))
        right = g.eye_offset_to_world((0, 0, 0.01))[0]
        left = g.eye_offset_to_world((0, 0, -0.01))[0]
        # right eye (x<0) moves +x, left eye (x>0) moves -x: both towards the nose
        self.assertGreater(right, 0)
        self.assertLess(left, 0)


if __name__ == '__main__':
    unittest.main()
