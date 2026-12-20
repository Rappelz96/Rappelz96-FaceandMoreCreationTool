import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from faceforge.imageprep import (
    _exposure_and_shadows,
    enhance_image,
    save_enhanced_image,
)


class PhotoEnhancementTests(unittest.TestCase):
    def test_missing_face_model_falls_back_to_natural_general_correction(self):
        image = Image.new('RGB', (640, 480), (95, 90, 85))
        with patch('faceforge.imageprep.detect', side_effect=FileNotFoundError('model missing')):
            enhanced, details = enhance_image(image, {'mode': 'cpu'})
        self.assertEqual(enhanced.mode, 'RGB')
        self.assertEqual(enhanced.size, image.size)
        self.assertFalse(details['face_detected'])
        self.assertFalse(details['ai_reconstruction'])
        self.assertFalse(details['hair_segmentation'])

    def test_shadow_lift_is_local_and_preserves_highlight_detail(self):
        height = width = 160
        values = np.tile(np.linspace(45, 180, height, dtype=np.uint8)[:, None], (1, width))
        rgb = np.repeat(values[..., None], 3, axis=2)
        import cv2
        corrected, metadata = _exposure_and_shadows(rgb, 0.8, cv2, None)
        shadow_delta = int(corrected[10, 80, 0]) - int(rgb[10, 80, 0])
        highlight_delta = int(corrected[-10, 80, 0]) - int(rgb[-10, 80, 0])
        self.assertGreater(shadow_delta, highlight_delta)
        self.assertGreaterEqual(shadow_delta, 5)
        self.assertLessEqual(shadow_delta, 18)
        self.assertGreaterEqual(metadata['shadow_lift'], shadow_delta - 2)

    def test_zero_strength_is_identity_preserving_without_resizing(self):
        source = np.random.default_rng(42).integers(0, 256, (480, 640, 3), dtype=np.uint8)
        with patch('faceforge.imageprep.detect', return_value=None):
            image, metadata = enhance_image(Image.fromarray(source), {'mode': 'cpu'}, strength=0)
        np.testing.assert_array_equal(np.asarray(image), source)
        self.assertEqual(metadata['strength'], 0.0)

    def test_alpha_is_preserved_in_preview_pipeline(self):
        pixels = np.zeros((480, 640, 4), dtype=np.uint8)
        pixels[..., :3] = (90, 110, 125)
        pixels[:, 11:, 3] = 255
        source = Image.fromarray(pixels, 'RGBA')
        with patch('faceforge.imageprep.detect', return_value=None):
            result, _ = enhance_image(source, {'mode': 'cpu'})
        self.assertEqual(result.mode, 'RGBA')
        self.assertEqual(result.getchannel('A').getpixel((0, 20)), 0)
        self.assertEqual(result.getchannel('A').getpixel((100, 20)), 255)

    def test_save_is_atomic_copy_and_never_touches_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original = root / 'original.png'
            original.write_bytes(b'original bytes')
            target = root / '_optimized' / 'copy.png'
            image = Image.new('RGB', (32, 24), (120, 80, 60))
            saved = save_enhanced_image(image, target)
            self.assertEqual(saved, str(target))
            self.assertEqual(original.read_bytes(), b'original bytes')
            with Image.open(target) as output:
                self.assertEqual(output.size, (32, 24))
            self.assertEqual(sorted(p.name for p in target.parent.iterdir()), ['copy.png'])

    def test_existing_face_model_path_still_calls_landmark_aware_delight(self):
        landmarks = np.zeros((478, 3), dtype=np.float64)
        angles = np.linspace(0, 2 * np.pi, 37, endpoint=False)
        for index, angle in zip((10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                                 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                                 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109), angles):
            landmarks[index] = (320 + 130 * np.cos(angle), 240 + 175 * np.sin(angle), 0)
        landmarks[10] = (320, 70, 0)
        landmarks[152] = (320, 410, 0)
        source = Image.new('RGB', (640, 480), (110, 95, 85))
        with (patch('faceforge.imageprep.detect', return_value=landmarks),
              patch('faceforge.skinlight.delight', side_effect=lambda rgb, _lm, mix: rgb) as delight,
              patch('faceforge.performance.photo_median', side_effect=lambda rgb, _cfg: (rgb, 'Test CPU'))):
            enhanced, details = enhance_image(source, {'mode': 'cpu'})
        self.assertTrue(details['face_detected'])
        self.assertTrue(details['face_shadow_correction'])
        delight.assert_called_once()
        self.assertEqual(enhanced.size, source.size)


class PhotoTranslationTests(unittest.TestCase):
    def test_every_language_file_has_photo_studio_texts(self):
        root = Path(__file__).resolve().parents[1]
        source = ((root / 'FaceForge.pyw').read_text(encoding='utf-8')
                  + (root / 'faceforge' / 'texts.py').read_text(encoding='utf-8'))
        keys = set(re.findall(r"'(photo_enhance_\w+)': \(", source))
        self.assertEqual(len(keys), 17)
        files = list((root / 'lang').glob('*.json'))
        self.assertEqual(len(files), 27)
        for file in files:
            if file.stem in ('de', 'en'):
                continue
            texts = json.loads(file.read_text(encoding='utf-8'))
            for key in keys:
                self.assertTrue(texts.get(key), (file.stem, key))
            self.assertIn('{error}', texts['photo_enhance_error'], file.stem)


if __name__ == '__main__':
    unittest.main()
