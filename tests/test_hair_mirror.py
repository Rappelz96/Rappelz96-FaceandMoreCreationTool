import unittest

import numpy as np

from faceforge.hair_mirror import mirror_mesh
from pesfmt.fmdl import Mesh


class Mirror(unittest.TestCase):
    def mesh(self):
        vertices = {'position': np.array([[1, 0, 0], [2, 0, 0], [1, 1, 0]], np.float32),
                    'normal': np.array([[0.5, 0, 0.5, 1]] * 3, np.float16),
                    'tangent': np.array([[1, 0, 0, 1]] * 3, np.float16),
                    'uv0': np.array([[0.25, 0.5]] * 3, np.float16)}
        return Mesh(None, vertices, np.array([0, 1, 2], np.uint16))

    def test_mirrors_geometry_and_winding(self):
        mesh = self.mesh()
        mirror_mesh(mesh, skin_uv=True)
        self.assertEqual(mesh.positions()[:, 0].tolist(), [-1, -2, -1])
        self.assertEqual(mesh.vertices['normal'][0, 0], -0.5)
        self.assertEqual(mesh.vertices['tangent'][0, 3], -1)
        self.assertEqual(mesh.indices.tolist(), [0, 2, 1])
        self.assertEqual(float(mesh.uvs(0)[0, 0]), 0.75)

    def test_twice_is_the_original(self):
        mesh, fresh = self.mesh(), self.mesh()
        mirror_mesh(mesh, False)
        mirror_mesh(mesh, False)
        for key in fresh.vertices:
            self.assertTrue((mesh.vertices[key] == fresh.vertices[key]).all(), key)
        self.assertEqual(mesh.indices.tolist(), fresh.indices.tolist())


if __name__ == '__main__':
    unittest.main()
