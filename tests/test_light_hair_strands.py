import unittest

import numpy as np

from faceforge import hairmatch
from faceforge.skintone import clean_forehead_strands


class LightHairTest(unittest.TestCase):
    def test_blond_with_dark_roots_is_measured_from_the_light_part(self):
        pixels = np.array([[105, 80, 60]] * 40 + [[190, 165, 130]] * 60, np.float64)
        self.assertGreater(hairmatch.hair_tone(pixels)[0], 160)

    def test_dark_hair_with_highlights_stays_dark(self):
        pixels = np.array([[40, 30, 25]] * 60 + [[190, 165, 130]] * 40, np.float64)
        self.assertLess(hairmatch.hair_tone(pixels)[0], 60)


class ForeheadStrandTest(unittest.TestCase):
    def skin(self):
        return np.full((1024, 1024, 4), (180.0, 140.0, 120.0, 255.0), np.float32)

    def test_painted_strands_are_removed(self):
        tex = self.skin()
        for x in range(380, 660, 40):
            tex[180:290, x:x + 4, :3] = 30
        out, share = clean_forehead_strands(tex)
        self.assertGreater(share, 0.015)
        self.assertGreater(out[230, 421, 0], 150)

    def test_clean_forehead_is_untouched(self):
        tex = self.skin()
        out, share = clean_forehead_strands(tex)
        self.assertIs(out, tex)
        self.assertEqual(share, 0.0)


class FaceCheckTest(unittest.TestCase):
    def keys(self, measures, broken=()):
        from faceforge.quality import face_check
        return [k for k, _ in face_check('x', measures, inspect=lambda *_: {'issues': list(broken)})]

    def test_unmeasured_is_never_reported_as_fine(self):
        keys = self.keys(None)
        self.assertIn('quality_unmeasured', keys)
        self.assertNotIn('issue_none', keys)

    def test_problems_come_with_advice(self):
        keys = self.keys({'skin': 9, 'hair': 30, 'hair_overlap': 0.6, 'shading': 0.8}, ['missing texture 1/a'])
        for key in ('quality_files_bad', 'issue_skin', 'issue_hair_colour', 'quality_advice_hair', 'quality_advice_skin'):
            self.assertIn(key, keys)

    def test_clean_face(self):
        self.assertIn('issue_none', self.keys({'skin': 1, 'hair': 3, 'hair_overlap': 0.6, 'shading': 0.8}))


if __name__ == '__main__':
    unittest.main()
