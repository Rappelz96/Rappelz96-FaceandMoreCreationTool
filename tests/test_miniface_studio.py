import os
import tempfile
import unittest

import numpy as np
from PIL import Image

from faceforge import miniface_studio as ms


def landmarks():
    L = np.zeros((478, 3))
    L[10] = (200, 100, 0)
    L[152] = (200, 300, 0)
    L[1] = (200, 200, 0)
    return L


class MinifaceStudioTests(unittest.TestCase):
    def setUp(self):
        self.photo = np.full((500, 400, 3), 120, np.uint8)
        self.alpha = np.zeros((500, 400), np.uint8)
        self.alpha[80:450, 100:300] = 255

    def test_frame_size_and_zoom_changes_view(self):
        a = ms.frame(self.photo, landmarks(), self.alpha, 1.0)
        b = ms.frame(self.photo, landmarks(), self.alpha, 1.5)
        self.assertEqual(a.size, (256, 256))
        self.assertNotEqual(np.asarray(a).tobytes(), np.asarray(b).tobytes())

    def test_clamp(self):
        self.assertEqual(ms.clamp(9, -9, 9), (ms.ZOOM[1], ms.SHIFT[0], ms.SHIFT[1]))

    def test_save_roundtrip_backup_and_size_check(self):
        image = ms.frame(self.photo, landmarks(), self.alpha)
        with tempfile.TemporaryDirectory() as root:
            path = ms.miniface_path(root, '123')
            self.assertIsNone(ms.read_miniface(path))
            _, backup = ms.save(image, path)
            self.assertIsNone(backup)
            first = path.read_bytes()
            self.assertEqual(ms.read_miniface(path).size, (256, 256))
            _, backup = ms.save(ms.frame(self.photo, landmarks(), self.alpha, 1.3), path)
            self.assertEqual(backup.read_bytes(), first)
            with self.assertRaises(ValueError):
                ms.save(Image.new('RGBA', (64, 64)), path)
            self.assertFalse(os.path.exists(str(path) + '.tmp'))




class KeepPersonTests(unittest.TestCase):
    def test_stray_blob_is_removed_and_nearby_part_kept(self):
        from faceforge.exports import keep_person
        alpha = np.zeros((200, 300), np.uint8)
        alpha[50:150, 50:120] = 255          # person
        alpha[60:70, 123:130] = 255          # strand 3 px from the person: kept
        alpha[40:180, 250:290] = 255         # far blob: removed
        out = keep_person(alpha, (80, 100))
        self.assertEqual(int(out[100, 270]), 0)
        self.assertEqual(int(out[100, 80]), 255)
        self.assertEqual(int(out[65, 126]), 255)


if __name__ == '__main__':
    unittest.main()
