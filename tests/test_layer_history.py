import unittest

from faceforge import texture_layers as tl


class HistoryTests(unittest.TestCase):
    def test_undo_redo(self):
        layers = []
        h = tl.History(layers)
        layers.append(tl.Layer('a.png'))
        self.assertTrue(h.record(layers))
        layers[0].opacity = 0.5
        self.assertTrue(h.record(layers))
        self.assertFalse(h.record(layers))              # unchanged: no new step
        self.assertEqual(h.undo()[0].opacity, 1.0)
        self.assertEqual(h.undo(), [])
        self.assertFalse(h.can_undo())
        self.assertEqual(h.redo()[0].path, 'a.png')
        self.assertEqual(h.redo()[0].opacity, 0.5)
        self.assertFalse(h.can_redo())

    def test_new_step_drops_redo_and_limit(self):
        layers = [tl.Layer('a.png')]
        h = tl.History(layers)
        layers[0].x = 0.1
        h.record(layers)
        h.undo()
        layers[0].x = 0.9
        h.record(layers)
        self.assertFalse(h.can_redo())
        for i in range(150):
            layers[0].x = i / 1000
            h.record(layers)
        self.assertLessEqual(len(h.states), tl.History.LIMIT)

    def test_snapshots_are_independent(self):
        layers = [tl.Layer('a.png')]
        h = tl.History(layers)
        layers[0].scale = 3
        self.assertEqual(h.states[0][0].scale, 1.0)

    def test_move(self):
        layers = [tl.Layer('a'), tl.Layer('b'), tl.Layer('c')]
        self.assertEqual(tl.move(layers, 0, 1), 1)
        self.assertEqual([l.path for l in layers], ['b', 'a', 'c'])
        self.assertEqual(tl.move(layers, 0, -1), 0)     # at the edge: stays
        self.assertEqual(tl.move(layers, 2, 1), 2)


if __name__ == '__main__':
    unittest.main()


class ValidateTests(unittest.TestCase):
    def test_validate(self):
        from PIL import Image
        red = Image.new('RGBA', (16, 16), (255, 0, 0, 255))
        clear = Image.new('RGBA', (16, 16), (255, 0, 0, 0))
        images = {'r': red, 'c': clear}
        self.assertEqual(tl.validate([tl.Layer('r')], (256, 256), images), [])
        self.assertTrue(tl.validate([], (256, 256), images))
        self.assertTrue(tl.validate([tl.Layer('c')], (256, 256), images))
        self.assertTrue(tl.validate([tl.Layer('r', x=5.0, y=5.0)], (256, 256), images))     # far outside
        self.assertTrue(tl.validate([tl.Layer('r', blend='x')], (256, 256), images))


if __name__ == '__main__':
    unittest.main()
