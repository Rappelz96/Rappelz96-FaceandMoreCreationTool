import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from PIL import Image

from faceforge import scalp

UV = {'top': [0.5, 0.19], 'brow_r': [0.37, 0.27], 'brow_l': [0.63, 0.27]}


class HairlessTests(TestCase):
    def test_painted_hair_is_replaced_but_face_and_ears_stay(self):
        # brown painted hair on the whole texture, also on the forehead
        texture = Image.new('RGBA', (256, 256), (90, 60, 40, 255))
        with patch.object(scalp, 'scalp_mask', return_value=np.zeros((256, 256), np.float32)):
            out, share = scalp.paint_scalp(texture, None, UV, 0.0, (230, 170, 150), density=0.97, bald=True)
        out = np.asarray(out)[..., :3].astype(float)
        for u, v in ((0.5, 0.05), (0.5, 0.23), (0.1, 0.25), (0.05, 0.7), (0.95, 0.7)):
            self.assertLess(np.abs(out[int(v * 256), int(u * 256)] - (230, 170, 150)).max(), 25, (u, v))
        for u, v in ((0.5, 0.55), (0.37, 0.34), (0.142, 0.47), (0.5, 0.95)):
            np.testing.assert_allclose(out[int(v * 256), int(u * 256)], (90, 60, 40), atol=2)
        self.assertGreater(share, 0.3)

    def test_no_language_still_says_bald(self):
        root = Path(__file__).resolve().parents[1]
        for file in (root / 'lang').glob('*.json'):
            if file.stem in ('de', 'en'):
                continue
            texts = json.loads(file.read_text(encoding='utf-8'))
            self.assertEqual(texts['hair_bald'], texts['hair_cat_bald'], file.stem)
        source = ((root / 'FaceForge.pyw').read_text(encoding='utf-8')
                  + (root / 'faceforge' / 'texts.py').read_text(encoding='utf-8'))
        self.assertNotIn("('Glatze', 'Bald')", source)
