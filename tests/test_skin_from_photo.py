import json
import os
import tempfile
import unittest
from pathlib import Path

from faceforge import skin_from_photo as sp

HERE = Path(__file__).resolve().parent.parent
MODEL = HERE.parent / 'FaceForge' / 'models' / 'face_landmarker.task'


def first_face():
    index = HERE / 'cache' / 'hair_index.json'
    if not index.is_file():
        return None
    for folder in json.load(open(index, encoding='utf-8'))['heads']:
        if os.path.isdir(folder):
            return folder
    return None


class SkinFromPhotoTests(unittest.TestCase):
    def test_reference_uvs_fallback_needs_index_or_face(self):
        with self.assertRaises(Exception):
            sp.reference_uvs(None, index_path=str(HERE / 'does-not-exist.json'))

    @unittest.skipUnless(first_face() and MODEL.is_file(), 'needs a face in the hair index and the landmark model')
    def test_copy_only_and_original_untouched(self):
        from PIL import Image
        from faceforge import landmarks
        landmarks.MODEL = str(MODEL)
        face = first_face()
        before = (Path(face) / 'sourceimages' / '#windx11' / 'face_bsm_alp.ftex').read_bytes()
        photo = Image.new('RGB', (64, 64), (200, 150, 120))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(Exception):                   # no face in a flat picture: nothing written
                sp.apply_photo_skin(face, photo, Path(tmp) / 'copy')
            self.assertFalse((Path(tmp) / 'copy').exists())
            with self.assertRaises(Exception):                    # inside the original: refused, nothing written
                sp.apply_photo_skin(face, photo, Path(face) / 'inside')
            self.assertFalse((Path(face) / 'inside').exists())
        self.assertEqual(before, (Path(face) / 'sourceimages' / '#windx11' / 'face_bsm_alp.ftex').read_bytes())


if __name__ == '__main__':
    unittest.main()


class BlendSkinTests(unittest.TestCase):
    def test_blend_mixes_colours_and_keeps_alpha(self):
        from PIL import Image
        from faceforge.skin_from_photo import blend_skin
        old = Image.new('RGBA', (8, 8), (100, 100, 100, 40))
        new = Image.new('RGBA', (8, 8), (200, 0, 100, 255))
        for share, expect in ((0.0, (100, 100, 100)), (0.5, (150, 50, 100)), (1.0, (200, 0, 100))):
            out = blend_skin(old, new, share).getpixel((3, 3))
            self.assertEqual(out[:3], expect)
            self.assertEqual(out[3], 40)
