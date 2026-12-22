import unittest

import numpy as np
from PIL import Image

from faceforge import clip_embed as ce


@unittest.skipUnless(ce.available(), 'CLIP files not present')
class ClipTests(unittest.TestCase):
    def test_tokenize_known_ids(self):
        ids = ce.tokenize('a photo of a cat')
        self.assertEqual(ids[0], ce.START)
        self.assertEqual(ids[-1], ce.END)
        self.assertEqual(ids, [49406, 320, 1125, 539, 320, 2368, 49407])      # the reference CLIP tokenisation

    def test_vectors_are_unit_and_text_matches_text(self):
        a, b, c = ce.text_vector('short hair'), ce.text_vector('short hair'), ce.text_vector('a red car')
        self.assertAlmostEqual(float(np.linalg.norm(a)), 1.0, places=5)
        self.assertGreater(float(a @ b), float(a @ c))
        v = ce.image_vector(Image.new('RGB', (300, 200), (120, 100, 90)))
        self.assertEqual(v.shape, (512,))
        self.assertEqual(ce.profile(v).shape, (len(ce.PROMPTS),))


if __name__ == '__main__':
    unittest.main()
