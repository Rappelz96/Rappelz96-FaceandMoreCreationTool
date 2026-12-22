import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from faceforge import skin_match, texts


def _texture():
    rng = np.random.default_rng(1)
    rgba = np.zeros((64, 64, 4), np.uint8)
    rgba[..., :3] = (150 + rng.integers(-3, 3, (64, 64, 3))).astype(np.uint8)
    rgba[..., 3] = 7
    return rgba


class SkinMatchTests(unittest.TestCase):
    def test_only_the_chosen_steps_run_and_alpha_stays(self):
        tex = _texture()
        with mock.patch.object(skin_match.skintone, 'even_skin_tone', side_effect=lambda t, r: (t, {'x': 1})) as tone, \
                mock.patch.object(skin_match.skintone, 'calm_eye_surround', side_effect=lambda t, r: (t, {'changed': 0})) as shine, \
                mock.patch.object(skin_match.skintone, 'match_eye_hue', side_effect=lambda t, r: t + 1) as hue:
            rgba, info = skin_match.match_skin(tex, {}, ('hue',))
        self.assertFalse(tone.called or shine.called)
        self.assertTrue(hue.called)
        self.assertEqual(set(info), {'hue', 'changed'})
        self.assertTrue(info['changed'])
        self.assertEqual(rgba.shape, tex.shape)
        self.assertTrue((tex[..., 3] == 7).all())               # the input is not changed

    def test_all_steps_by_default_and_unknown_step_is_refused(self):
        with mock.patch.object(skin_match.skintone, 'even_skin_tone', side_effect=lambda t, r: (t, {})) as tone, \
                mock.patch.object(skin_match.skintone, 'calm_eye_surround', side_effect=lambda t, r: (t, {})) as shine, \
                mock.patch.object(skin_match.skintone, 'match_eye_hue', side_effect=lambda t, r: t) as hue:
            _rgba, info = skin_match.match_skin(_texture(), {})
        self.assertTrue(tone.called and shine.called and hue.called)
        self.assertFalse(info['changed'])
        with self.assertRaises(skin_match.SkinMatchError):
            skin_match.match_skin(_texture(), {}, ('tone', 'sparkle'))

    def test_write_copy_refuses_a_face_without_skin_and_an_unchanged_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(skin_match.SkinMatchError):
                skin_match.write_copy(Path(tmp) / 'nope', Path(tmp) / 'out', ref_uv={})
            face = Path(tmp) / 'face'
            (face / 'sourceimages' / '#windx11').mkdir(parents=True)
            (face / 'sourceimages' / '#windx11' / 'face_bsm_alp.ftex').write_bytes(b'x')
            same = np.zeros((4, 4, 4), np.uint8)
            with mock.patch.object(skin_match.Ftex, 'read') as read, \
                    mock.patch.object(skin_match, 'match_skin', return_value=(same, {'changed': False})):
                read.return_value.image.return_value = Image.fromarray(same, 'RGBA')
                with self.assertRaises(skin_match.SkinMatchError) as ctx:
                    skin_match.write_copy(face, Path(tmp) / 'out', ref_uv={})
            self.assertEqual(str(ctx.exception), 'nothing')
            self.assertFalse((Path(tmp) / 'out').exists())

    def test_texts_exist_in_german_and_english(self):
        for key in ('btn', 'title', 'tone', 'shine', 'hue', 'preview', 'write', 'note', 'nothing', 'problem',
                    'info_tone', 'info_shine'):
            self.assertIn('sm_' + key, texts.T)
        self.assertIn('{e}', texts.T['sm_problem'][0])


if __name__ == '__main__':
    unittest.main()
