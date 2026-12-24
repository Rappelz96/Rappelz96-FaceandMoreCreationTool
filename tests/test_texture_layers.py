import tempfile
import unittest
from pathlib import Path

from PIL import Image

from faceforge import texture_layers as tl


class LayerTests(unittest.TestCase):
    def setUp(self):
        self.base = Image.new('RGBA', (64, 64), (200, 150, 100, 77))
        self.dot = Image.new('RGBA', (8, 8), (0, 0, 255, 255))

    def test_alpha_of_base_is_kept_and_layer_lands_in_place(self):
        layer = tl.Layer('d', x=0.5, y=0.5, scale=16.0)   # 64 px texture: factor 1.0, the 8 px PNG as is
        out = tl.render(self.base, [layer], {'d': self.dot})
        self.assertEqual(out.getpixel((32, 32))[3], 77)
        self.assertEqual(out.getpixel((32, 32))[:3], (0, 0, 255))
        self.assertEqual(out.getpixel((2, 2)), (200, 150, 100, 77))

    def test_opacity_disabled_and_multiply(self):
        half = tl.render(self.base, [tl.Layer('d', opacity=0.5)], {'d': self.dot})
        self.assertEqual(half.getpixel((32, 32))[:3], (100, 75, 177))
        off = tl.render(self.base, [tl.Layer('d', enabled=False)], {'d': self.dot})
        self.assertEqual(off.getpixel((32, 32)), (200, 150, 100, 77))
        mul = tl.render(self.base, [tl.Layer('d', blend='multiply')], {'d': self.dot})
        self.assertEqual(mul.getpixel((32, 32))[:3], (0, 0, 100))
        with self.assertRaises(ValueError):
            tl.render(self.base, [tl.Layer('d', blend='x')], {'d': self.dot})

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'l.json'
            tl.save_layers([tl.Layer('a.png', x=0.3, rotation=45)], target)
            loaded = tl.load_layers(target)
            self.assertEqual((loaded[0].path, loaded[0].x, loaded[0].rotation), ('a.png', 0.3, 45))

    def test_layer_outside_texture_is_ignored(self):
        out = tl.render(self.base, [tl.Layer('d', x=5.0)], {'d': self.dot})
        self.assertEqual(out.tobytes(), self.base.tobytes())


class ApplyTests(unittest.TestCase):
    def test_apply_to_copy_with_real_texture(self):
        root = Path(__file__).resolve().parent.parent.parent
        candidates = list(root.glob('Spieltest-0.66/2-*/125831/sourceimages'))
        if not candidates:
            self.skipTest('no real face available')
        face_dir = candidates[0].parent
        with tempfile.TemporaryDirectory() as folder:
            dot = Path(folder) / 'dot.png'
            Image.new('RGBA', (64, 64), (255, 0, 0, 255)).save(dot)
            written = tl.apply_to_copy(face_dir, 'face_bsm_alp', [tl.Layer(str(dot), scale=4.0)], Path(folder) / 'copy')
            from pesfmt.ftex import Ftex
            image = Ftex.read(written).image().convert('RGBA')
            w, h = image.size
            self.assertGreater(image.getpixel((w // 2, h // 2))[0], 200)


class LayerMemoryTests(unittest.TestCase):
    def test_layers_are_kept_per_face_folder_and_texture(self):
        with tempfile.TemporaryDirectory() as folder:
            memory, face = Path(folder) / 'Data' / 'memory.json', Path(folder) / 'face'
            face.mkdir()
            self.assertIsNone(tl.recall_layers(face, 'face_bsm_alp', memory))
            layer = tl.Layer('scar.png', x=0.3, scale=2.0, flip=True)
            tl.remember_layers(face, 'face_bsm_alp', [layer], memory)
            self.assertEqual(tl.recall_layers(face, 'face_bsm_alp', memory), [layer])
            self.assertIsNone(tl.recall_layers(face, 'face_nrm', memory))
            self.assertIsNone(tl.recall_layers(Path(folder) / 'other', 'face_bsm_alp', memory))
            tl.remember_layers(face, 'face_bsm_alp', [], memory)
            self.assertEqual(tl.recall_layers(face, 'face_bsm_alp', memory), [])
            self.assertEqual(list(face.iterdir()), [])

    def test_a_damaged_memory_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Path(folder) / 'memory.json'
            memory.write_text('{broken', encoding='utf-8')
            self.assertIsNone(tl.recall_layers(folder, 'face_bsm_alp', memory))


if __name__ == '__main__':
    unittest.main()
