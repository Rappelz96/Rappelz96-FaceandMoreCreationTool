import unittest
from types import SimpleNamespace

import numpy as np

from faceforge import gpu_raster, gpu_view


def quad(z, alpha_test=False, half=1.0):
    pos = np.array([[-half, -half, z], [half, -half, z], [half, half, z], [-half, half, z]], np.float64)
    return SimpleNamespace(pos=pos, nrm=np.tile((0.0, 0.0, 1.0), (4, 1)),
                           uv=np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float64),
                           faces=np.array([[0, 1, 2], [0, 2, 3]]), alpha_test=alpha_test)


def plain(r, g, b, a=255):
    return np.full((4, 4, 4), (r, g, b, a), np.float32)


@unittest.skipUnless(gpu_raster.available() and gpu_raster.renderer_name(), 'no graphics card')
class GpuViewTest(unittest.TestCase):
    def draw(self, parts, images, layers):
        return gpu_view.draw_view(parts, images, 200, np.eye(3), np.zeros(2), 0.02, (38, 42, 48), None, layers)

    def test_opaque_surface_and_background(self):
        out = self.draw([quad(0.0, half=1.0)], [plain(200, 100, 50)], 2)
        self.assertEqual(out[100, 100].tolist(), [200, 100, 50])
        self.assertEqual(out[5, 5].tolist(), [38, 42, 48])

    def test_two_hair_layers_blend_front_to_back(self):
        parts = [quad(0.0), quad(0.5, True), quad(1.0, True)]
        out = self.draw(parts, [plain(100, 100, 100), plain(200, 0, 0, 128), plain(0, 200, 0, 128)], 2)
        a = 128 / 255
        want = [a * 0 + (1 - a) * a * 200 + (1 - a) ** 2 * 100, a * 200 + (1 - a) ** 2 * 100, (1 - a) ** 2 * 100]
        np.testing.assert_allclose(out[100, 100], want, atol=2)

    def test_hair_behind_the_surface_is_hidden(self):
        out = self.draw([quad(0.0), quad(-1.0, True)], [plain(100, 100, 100), plain(0, 200, 0, 255)], 2)
        self.assertEqual(out[100, 100].tolist(), [100, 100, 100])

    def test_faint_hair_outside_the_head_leaves_no_dark_square(self):
        out = self.draw([quad(0.0, half=0.5), quad(1.0, True)], [plain(100, 100, 100), plain(0, 0, 0, 0)], 2)
        self.assertEqual(out[10, 10].tolist(), [38, 42, 48])


if __name__ == '__main__':
    unittest.main()
