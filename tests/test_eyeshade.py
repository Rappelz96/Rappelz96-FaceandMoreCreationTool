from unittest import TestCase

import numpy as np

from faceforge.eyeshade import soften_eye_sockets

UV = {'brow_r': [0.37, 0.27], 'brow_l': [0.63, 0.27]}


def skin(socket):
    a = np.full((512, 512, 4), (200, 160, 140, 255), np.uint8)
    for u in (0.37, 0.63):
        a[int(.31 * 512):int(.40 * 512), int((u - .07) * 512):int((u + .07) * 512), :3] = socket
    return a


class EyeShadeTests(TestCase):
    def test_dark_sockets_are_lifted_and_the_rest_stays(self):
        dark = skin((60, 45, 40))
        out = np.asarray(soften_eye_sockets(dark, skin((190, 150, 132)), UV)).astype(int)
        self.assertGreater(out[182, 189, 0], 90)
        for y, x in ((50, 50), (260, 256), (450, 190)):
            np.testing.assert_allclose(out[y, x], dark[y, x], atol=1)

    def test_it_never_darkens(self):
        light = skin((230, 190, 170))
        out = np.asarray(soften_eye_sockets(light, skin((60, 45, 40)), UV))
        np.testing.assert_array_equal(out, light)
