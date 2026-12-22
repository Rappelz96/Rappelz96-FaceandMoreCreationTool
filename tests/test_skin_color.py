import unittest

import numpy as np

from faceforge import skin_color as sc

REF = {'nose': (0.5, 0.5), 'chin': (0.5, 0.8), 'right': (0.2, 0.5), 'left': (0.8, 0.5), 'top': (0.5, 0.1),
       'brow_r': (0.38, 0.35), 'brow_l': (0.62, 0.35)}


def skin(size=128, colour=(200, 140, 120)):
    """Skin everywhere, dark hair on the top 12 %, so the colour gate has something to exclude."""
    tex = np.zeros((size, size, 4), np.uint8)
    tex[..., :3] = colour
    tex[..., 3] = 77
    tex[: int(size * 0.12), :, :3] = (25, 20, 18)
    return tex


def setup():
    tex = skin()
    median = sc.measure(tex, sc.seed_weights(sc.WORK, REF))
    return tex, median, sc.skin_weights(tex, REF, 0.0, median)


class SkinColorTests(unittest.TestCase):
    def test_mask_covers_skin_including_neck_but_not_hair(self):
        tex, median, weights = setup()
        self.assertEqual(weights.shape, (128, 128))
        self.assertGreater(float(weights[64, 64]), 0.5)          # face area
        self.assertGreater(float(weights[120, 64]), 0.9)         # neck: same skin colour, far from the face points
        self.assertLess(float(weights[4, 64]), 0.05)             # dark hair stays out
        self.assertAlmostEqual(float(median[0]), float(sc.rgb_to_lab((200, 140, 120))[0]), delta=2.0)

    def test_softness_widens_the_edge(self):
        tex, median, sharp = setup()
        soft = sc.skin_weights(tex, REF, 1.0, median)
        self.assertGreater(float(soft[int(128 * 0.12) - 3, 64]), float(sharp[int(128 * 0.12) - 3, 64]))

    def test_no_change_without_offset(self):
        tex, median, weights = setup()
        self.assertTrue((sc.retone(tex, weights, np.zeros(3)) == tex).all())

    def test_brightness_and_warmth_move_the_measured_tone(self):
        tex, median, weights = setup()
        seed = sc.seed_weights(sc.WORK, REF)
        lighter = sc.measure(sc.retone(tex, weights, sc.offset(median, brightness=10)), seed)
        self.assertGreater(lighter[0], median[0] + 5)
        warmer = sc.measure(sc.retone(tex, weights, sc.offset(median, warmth=8)), seed)
        self.assertGreater(warmer[2], median[2] + 2)

    def test_match_reaches_the_target_and_alpha_is_kept(self):
        tex, median, weights = setup()
        seed = sc.seed_weights(sc.WORK, REF)
        target = sc.rgb_to_lab((120, 80, 60))
        out = sc.retone(tex, weights, sc.offset(median, target, 1.0))
        self.assertLess(float(np.abs(sc.measure(out, seed) - target).max()), 4.0)
        self.assertTrue((out[..., 3] == 77).all())
        half = sc.measure(sc.retone(tex, weights, sc.offset(median, target, 0.5)), seed)
        self.assertLess(abs(float(half[0]) - float((median[0] + target[0]) / 2)), 4.0)

    def test_hair_pixels_are_unchanged(self):
        tex, median, weights = setup()
        out = sc.retone(tex, weights, sc.offset(median, brightness=15))
        self.assertTrue((out[3, 64] == tex[3, 64]).all())
        self.assertFalse((out[64, 64] == tex[64, 64]).all())

    def test_offset_limits(self):
        d = sc.offset(np.zeros(3), brightness=99, warmth=99)
        self.assertEqual(float(d[0]), sc.BRIGHTNESS[1])
        self.assertAlmostEqual(float(d[2]), sc.WARMTH[1] * 0.6)

    def test_rgb_lab_roundtrip(self):
        back = sc.lab_to_rgb(sc.rgb_to_lab((200, 140, 120)))
        self.assertLessEqual(max(abs(a - b) for a, b in zip(back, (200, 140, 120))), 2)


if __name__ == '__main__':
    unittest.main()
