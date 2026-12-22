import unittest

import numpy as np

from faceforge import skintone

REF = {'nose': [0.5, 0.494], 'chin': [0.5, 0.747], 'right': [0.234, 0.433], 'left': [0.766, 0.433],
       'top': [0.5, 0.189], 'brow_r': [0.377, 0.288], 'brow_l': [0.622, 0.288]}


def skin(size=256):
    tex = np.zeros((size, size, 4), np.uint8)
    tex[..., :3] = (105, 68, 58)          # a dark, even skin
    tex[..., 3] = 200
    return tex


class EyeSurroundTests(unittest.TestCase):
    def test_a_bright_orange_patch_on_the_lid_is_calmed(self):
        tex = skin()
        tex[85:100, 90:110, :3] = (200, 147, 128)           # at about u 0.38, v 0.35
        out, info = skintone.calm_eye_surround(tex, REF)
        self.assertGreater(info['changed'], 5.0)
        before, after = tex[92, 100, :3].astype(int), out[92, 100, :3].astype(int)
        self.assertLess(int(after.sum()), int(before.sum()) - 60)
        self.assertTrue((out[..., 3] == tex[..., 3]).all())

    def test_even_skin_and_far_regions_stay(self):
        tex = skin()
        out, info = skintone.calm_eye_surround(tex, REF)
        self.assertLess(info['changed'], 1.0)
        self.assertTrue((out == tex).all())
        tex[200:215, 120:140, :3] = (200, 147, 128)         # a bright patch far from the eyes (chin)
        out, _ = skintone.calm_eye_surround(tex, REF)
        self.assertTrue((out[200:215, 120:140] == tex[200:215, 120:140]).all())


if __name__ == '__main__':
    unittest.main()
