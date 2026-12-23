"""Manual photo tools and hand-corrected eye and mouth points."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from faceforge import photo_points
from faceforge.photo_tools import Edit, apply, destination


class PhotoToolsTest(unittest.TestCase):
    def test_turn_mirror_crop_and_tone_keep_the_cut_out(self):
        image = Image.new('RGBA', (40, 80), (100, 100, 100, 0))
        out = apply(image, Edit(quarters=1, mirror=True, crop=(0, 0, 0.5, 1), brightness=1.2))
        self.assertEqual((out.size, out.mode, out.getpixel((0, 0))[3]), ((40, 40), 'RGBA', 0))

    def test_copies_never_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            first = destination(folder, 'x/face.jpg')
            Path(first).touch()
            self.assertNotEqual(destination(folder, 'x/face.jpg'), first)

    def test_correction_only_applies_to_its_own_photo(self):
        points = np.zeros((478, 3))
        points[:, :2] = np.random.default_rng(1).uniform(20, 180, (478, 2))
        found = photo_points.anchors(points)
        with tempfile.TemporaryDirectory() as folder:
            photo = str(Path(folder) / 'a.png')
            photo_points.save(photo, (200, 200), found, [[5, 0]] * 4)
            self.assertTrue(photo_points.use(photo))
            moved = photo_points.apply(points, 200, 200)
            self.assertGreater(float((photo_points.anchors(moved) - found)[:, 0].min()), 2)
            self.assertIs(photo_points.apply(points, 300, 200), points)
            other = points + 60
            self.assertIs(photo_points.apply(other, 200, 200), other)
            self.assertFalse(photo_points.use(photo + 'missing'))
            self.assertIs(photo_points.apply(points, 200, 200), points)


if __name__ == '__main__':
    unittest.main()
