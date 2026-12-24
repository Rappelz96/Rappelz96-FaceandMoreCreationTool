import glob
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np
from PIL import Image

from faceforge import texture_studio as ts
from pesfmt.ftex import Ftex

FACES = glob.glob(os.path.join(os.path.dirname(__file__), '..', '..', 'Bart-Test', 'Original', '*'))


@unittest.skipUnless(FACES, 'no sample face next to the sources')
class TextureStudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.face = os.path.join(self.tmp.name, 'src', '125831')
        shutil.copytree(FACES[0], self.face)
        self.stem = 'face_nrm'

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_and_describe(self):
        stems = [s for s, _ in ts.list_textures(self.face)]
        self.assertIn('face_bsm_alp', stems)
        self.assertGreater(ts.describe(ts.texture_dir(self.face) / (self.stem + '.ftex'))['width'], 0)

    def test_channels(self):
        img = Image.new('RGBA', (32, 32), (10, 20, 30, 40))
        self.assertEqual(ts.channel_image(img, 'g').getpixel((0, 0)), (20, 20, 20))
        self.assertEqual(ts.channel_image(img, 'a').getpixel((0, 0)), (40, 40, 40))
        self.assertEqual(ts.channel_image(img, 'rgb').getpixel((0, 0)), (10, 20, 30))
        self.assertEqual(ts.channel_image(img, 'rgba').size, (32, 32))
        with self.assertRaises(ValueError):
            ts.channel_image(img, 'x')

    def test_compare(self):
        a, b = Image.new('RGB', (10, 4), (255, 0, 0)), Image.new('RGB', (10, 4), (0, 0, 255))
        out = ts.compare_image(a, b, 0.5)
        self.assertEqual((out.getpixel((0, 0)), out.getpixel((9, 0))), ((255, 0, 0), (0, 0, 255)))
        with self.assertRaises(ValueError):
            ts.compare_image(a, Image.new('RGB', (5, 4)), 0.5)

    def test_export_png_roundtrip_into_copy_keeps_original(self):
        path = ts.texture_dir(self.face) / (self.stem + '.ftex')
        before = path.read_bytes()
        png = os.path.join(self.tmp.name, 'x.png')
        ts.export_png(path, png)
        with self.assertRaises(FileExistsError):
            ts.export_png(path, png)
        dest = os.path.join(self.tmp.name, 'copy', '125831')
        written = ts.import_png(self.face, self.stem, png, dest)
        self.assertEqual(path.read_bytes(), before)
        new, old = Ftex.read(written), Ftex.read(path)
        self.assertEqual((new.width, new.height, new.format, new.mip_count), (old.width, old.height, old.format, old.mip_count))
        diff = np.abs(np.asarray(new.image(), float) - np.asarray(old.image(), float))
        self.assertLess(diff.mean(), 1.0)                  # block codec re-encode noise: single pixels up to ~50, mean ~0.3

    def test_import_rejects_wrong_size_and_used_destination(self):
        png = os.path.join(self.tmp.name, 'small.png')
        Image.new('RGBA', (8, 8)).save(png)
        with self.assertRaises(ValueError):
            ts.import_png(self.face, self.stem, png, os.path.join(self.tmp.name, 'c1'))
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, 'c1')))
        full = os.path.join(self.tmp.name, 'full.png')
        Ftex.read(ts.texture_dir(self.face) / (self.stem + '.ftex')).image().save(full)
        with self.assertRaises(FileExistsError):
            ts.import_png(self.face, self.stem, full, os.path.join(self.face, 'inside'))

    def test_nothing_is_written_when_the_question_is_answered_with_no(self):
        png = os.path.join(self.tmp.name, 'same.png')
        ts.export_png(dict(ts.list_textures(self.face))[self.stem], png)
        dest, seen = os.path.join(self.tmp.name, 'asked'), []
        self.assertIsNone(ts.import_png(self.face, self.stem, png, dest, lambda s: seen.append(s) or False))
        self.assertFalse(os.path.exists(dest))
        self.assertEqual(seen[0]['share'], 0.0)
        self.assertEqual(seen[0]['old_size'], seen[0]['new_size'])


class UvLayoutTests(unittest.TestCase):
    def head(self):
        inside = SimpleNamespace(texture='face_bsm_alp', uv=[[0.1, 0.1], [0.9, 0.1], [0.5, 0.9]], faces=[[0, 1, 2]])
        outside = SimpleNamespace(texture='eye', uv=[[0.1, 0.1], [1.4, 0.1], [0.5, 0.9]], faces=[[0, 1, 2]])
        return SimpleNamespace(parts=[inside, outside])

    def test_maps_share_the_layout_of_their_colour_texture(self):
        head = self.head()
        for stem in ('face_nrm', 'face_srm', 'face_trm', 'face_bsm_alp'):
            self.assertEqual(ts.uv_stem(head, stem), 'face_bsm_alp', stem)
        self.assertEqual(ts.uv_stem(head, 'eye_nrm'), 'eye')
        self.assertEqual(ts.uv_stem(head, 'eye_occlusion_alp'), 'eye_occlusion_alp')

    def test_triangles_outside_the_texture_are_counted(self):
        self.assertEqual(ts.uv_outside(self.head(), 'face_bsm_alp'), (0, 1))
        self.assertEqual(ts.uv_outside(self.head(), 'eye'), (1, 1))


if __name__ == '__main__':
    unittest.main()
