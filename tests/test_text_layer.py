import tempfile
import unittest

from faceforge import texture_layers as tl


class TextLayerTests(unittest.TestCase):
    def test_text_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path = tl.text_png('BLESSED', folder)
            image = tl.load_png(path)
            self.assertGreater(image.width, image.height)
            self.assertGreater(image.getchannel('A').getextrema()[1], 200)     # drawn, not empty
            self.assertEqual(path, tl.text_png('  BLESSED ', folder))          # same content, same cached file
            self.assertNotEqual(path, tl.text_png('FAITH', folder))
            self.assertIsNone(tl.text_png('   ', folder))
            self.assertLessEqual(len(tl.text_png('x' * 100, folder)), 400)

    def test_text_layer_renders(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            path = tl.text_png('AB', folder)
            base = Image.new('RGBA', (512, 512), (200, 150, 120, 255))
            out = tl.render(base, [tl.Layer(path, 0.5, 0.5, 1.0)], {path: tl.load_png(path)})
            self.assertNotEqual(out.tobytes(), base.tobytes())


if __name__ == '__main__':
    unittest.main()
