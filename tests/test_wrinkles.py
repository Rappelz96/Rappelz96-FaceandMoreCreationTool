import unittest

import numpy as np
from PIL import Image

from faceforge import skin_match, wrinkles

REF = {'top': (0.5, 0.216), 'chin': (0.5, 0.764), 'nose': (0.5, 0.494), 'right': (0.234, 0.433), 'left': (0.766, 0.433),
       'brow_r': (0.406, 0.287), 'brow_l': (0.618, 0.306), 'mouth': (0.5, 0.638)}


class Wrinkles(unittest.TestCase):
    def test_colour_only_darkens_along_the_lines_and_keeps_alpha(self):
        skin = np.full((512, 512, 4), (180, 140, 120, 200), np.uint8)
        aged = wrinkles.colour(skin, REF, 1.0)
        self.assertTrue((aged[..., 3] == 200).all())
        self.assertGreater((aged[..., :3] != skin[..., :3]).any(axis=2).sum(), 500)
        self.assertTrue((aged[:40] == skin[:40]).all())                  # hair area above the forehead
        self.assertTrue((wrinkles.colour(skin, REF, 0.0) == skin).all())

    def test_relief_keeps_blue_and_alpha_and_flat_skin(self):
        flat = Image.new('RGBA', (512, 512), (128, 128, 0, 255))
        bent = np.asarray(wrinkles.relief(flat, REF, 1.0))
        self.assertTrue((bent[..., 2] == 0).all() and (bent[..., 3] == 255).all())
        self.assertNotEqual(int(bent[..., 1].min()), 128)
        self.assertTrue((bent[:40, :, :2] == 128).all())

    def test_zero_strength_changes_nothing(self):
        skin = np.full((64, 64, 4), 100, np.uint8)
        _rgba, info = skin_match.match_skin(skin, REF, (), wrinkles=0.0)
        self.assertFalse(info['changed'])

    def test_pipette_takes_the_median_around_the_click(self):
        from faceforge.skin_match_ui import colour_at
        image = Image.new('RGB', (20, 20), (150, 110, 90))
        image.putpixel((10, 10), (255, 255, 255))                    # a highlight
        self.assertEqual(colour_at(image, 10, 10), (150.0, 110.0, 90.0))
        self.assertEqual(colour_at(image, -5, 99), (150.0, 110.0, 90.0))


if __name__ == '__main__':
    unittest.main()
