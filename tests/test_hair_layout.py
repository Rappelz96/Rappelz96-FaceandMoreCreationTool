import unittest

import numpy as np

from faceforge.hair import skin_pairing

LINE = np.linspace(0.1, 0.9, 400)
OURS = np.stack([LINE, LINE], 1)
OTHER = np.stack([LINE, 1.0 - LINE], 1) + 0.02


class SkinPairingTests(unittest.TestCase):
    def test_a_usual_donor_uses_both_models(self):
        self.assertEqual(skin_pairing(OURS[:200], OURS[200:], OURS), 'all')

    def test_another_face_layout_leaves_the_hair_scalp(self):
        self.assertEqual(skin_pairing(OTHER, OURS[:300], OURS), 'hair')

    def test_stray_vertices_or_another_scalp_layout_are_refused(self):
        self.assertIsNone(skin_pairing(OTHER, OURS[:4], OURS))
        self.assertIsNone(skin_pairing(OURS, OTHER, OURS))


if __name__ == '__main__':
    unittest.main()
