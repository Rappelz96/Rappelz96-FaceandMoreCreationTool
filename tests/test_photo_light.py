import os
import tempfile
import unittest

import numpy as np
from PIL import Image

from faceforge import photo_light
from faceforge.photocheck import load_rgb
from tools import photo2face


def picture(top):
    """Smooth grey ramp whose brightest content is `top`."""
    ramp = np.linspace(20, top, 200).astype(np.uint8)
    return np.repeat(np.tile(ramp, (120, 1))[..., None], 3, axis=2)


class ExposureTests(unittest.TestCase):
    def test_well_lit_photo_is_returned_unchanged(self):
        rgb = picture(245)
        out, info = photo_light.correct(rgb)
        self.assertIs(out, rgb)
        self.assertFalse(info['changed'])

    def test_underexposed_photo_is_brightened_without_clipping(self):
        rgb = picture(120)
        out, info = photo_light.correct(rgb)
        self.assertGreater(info['ev'], 1.0)
        self.assertGreater(out.mean(), rgb.mean() * 1.5)
        self.assertLess(out.max(), 255)
        self.assertEqual(photo_light.describe(info), f"Belichtung {info['ev']:+.1f} EV")

    def test_shadow_step_needs_a_face(self):
        rgb = picture(245)
        out, stops = photo_light.even_shadow(rgb, None)
        self.assertIs(out, rgb)
        self.assertEqual(stops, 0.0)


class UprightTests(unittest.TestCase):
    def test_exif_orientation_is_applied_when_reading(self):
        image = Image.new('RGB', (80, 40), (250, 250, 250))
        exif = image.getexif()
        exif[0x0112] = 6                                    # turned by 90 degrees
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'phone.jpg')
            image.save(path, exif=exif)
            self.assertEqual(load_rgb(path).shape[:2], (80, 40))
            self.assertEqual(photo2face.read_photo(path).size, (40, 80))


if __name__ == '__main__':
    unittest.main()
