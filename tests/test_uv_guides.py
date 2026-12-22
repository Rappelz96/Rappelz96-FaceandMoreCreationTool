import unittest

from PIL import Image

from faceforge import texture_layers as tl


class UvGuideTests(unittest.TestCase):
    def test_guide_lines_include_centre_and_edges(self):
        xs, ys = tl.guide_lines((1024, 512), 8)
        self.assertEqual((xs[0], xs[-1], ys[0], ys[-1]), (0, 1024, 0, 512))
        self.assertIn(512, xs)
        self.assertEqual(len(xs), 9)
        xs3, _ = tl.guide_lines((100, 100), 3)
        self.assertIn(50, xs3)   # centre is added even if the grid has none

    def test_snap(self):
        self.assertEqual(tl.snap(0.505, 8, True), 0.5)
        self.assertEqual(tl.snap(0.56, 8, True), 0.56)
        self.assertEqual(tl.snap(0.505, 8, False), 0.505)

    def test_outline_matches_placement(self):
        image = Image.new('RGBA', (8, 4))
        corners = tl.outline(image, tl.Layer('d', x=0.5, y=0.5, scale=16.0), (64, 64))
        self.assertEqual([tuple(round(v) for v in c) for c in corners], [(28, 30), (36, 30), (36, 34), (28, 34)])
        turned = tl.outline(image, tl.Layer('d', x=0.5, y=0.5, scale=16.0, rotation=90), (64, 64))
        self.assertEqual([tuple(round(v) for v in c) for c in turned], [(30, 36), (30, 28), (34, 28), (34, 36)])

    def test_mirror_flips_position_image_and_rotation(self):
        layer = tl.Layer('d', x=0.25, y=0.4, rotation=30)
        twin = tl.mirrored(layer)
        self.assertEqual((twin.x, twin.y, twin.rotation, twin.flip), (0.75, 0.4, 330, True))
        self.assertEqual(tl.mirrored(twin).x, 0.25)
        self.assertFalse(tl.mirrored(twin).flip)
        self.assertEqual(layer.x, 0.25)   # the original is untouched

    def test_mirrored_render_is_left_right_symmetric(self):
        base = Image.new('RGBA', (64, 64), (255, 255, 255, 255))
        mark = Image.new('RGBA', (8, 8), (0, 0, 0, 0))
        mark.putpixel((0, 3), (255, 0, 0, 255))   # asymmetric: only the left edge
        layer = tl.Layer('m', x=0.25, y=0.5, scale=16.0)
        out = tl.render(base, [layer, tl.mirrored(layer)], {'m': mark})
        for y in range(64):
            for x in range(64):
                self.assertEqual(out.getpixel((x, y)), out.getpixel((63 - x, y)))

    def test_old_layer_files_without_flip_still_load(self):
        self.assertFalse(tl.Layer('a').flip)


if __name__ == '__main__':
    unittest.main()
