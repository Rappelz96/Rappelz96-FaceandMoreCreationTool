import unittest

from faceforge.hair_mirror import wants_mirror


class WantsMirrorTests(unittest.TestCase):
    def test_only_clearly_opposite_sides_turn_the_hair_around(self):
        self.assertTrue(wants_mirror(0.3, -0.2))
        self.assertFalse(wants_mirror(0.3, 0.2))           # same side
        self.assertFalse(wants_mirror(0.05, -0.4))         # the photo is not clearly one-sided
        self.assertFalse(wants_mirror(0.4, -0.02))         # the hairstyle is not
        self.assertFalse(wants_mirror(None, -0.4))


if __name__ == '__main__':
    unittest.main()
