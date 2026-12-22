import json
import unittest
from pathlib import Path

import numpy as np

from faceforge import commands, commands_more, skin_match, skintone, texts  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
NEW = ('warmer', 'cooler', 'ears_bigger', 'mouth_wider', 'mouth_narrower', 'eyes_closer', 'eyes_apart',
       'match_skin', 'auto_fit', 'compare', 'hair_swap')
REF = {'nose': (0.5, 0.5), 'chin': (0.5, 0.72), 'right': (0.3, 0.45), 'left': (0.7, 0.45), 'top': (0.5, 0.2),
       'brow_r': (0.4, 0.4), 'brow_l': (0.6, 0.4)}


class CommandTests(unittest.TestCase):
    def test_new_commands_are_known_in_every_language(self):
        for code in sorted(p.stem for p in (ROOT / 'lang').glob('*.json') if p.stem not in ('de', 'en')):   # de, en: texts.py
            data = json.loads((ROOT / 'lang' / f'{code}.json').read_text(encoding='utf-8'))
            for name in NEW:
                self.assertTrue(data.get('tp_cmd_' + name, '').strip(), (code, name))
            self.assertTrue(data.get('sm_photo', '').strip(), code)

    def test_phrases_are_found(self):
        t = lambda key: texts.T[key][0]
        self.assertEqual(commands.match('haut angleichen', t), 'match_skin')
        self.assertEqual(commands.match('bitte Haare anpassen', t), 'auto_fit')
        self.assertEqual(commands.match('Augen weiter auseinander', t), 'eyes_apart')
        self.assertEqual(commands.match('Foto vergleichen', t), 'compare')
        self.assertEqual(commands.match('Kinnbart', t), 'goatee')

    def test_every_command_does_something(self):
        for name in commands.COMMANDS:
            self.assertTrue(name in commands.STEPS or name in commands.ACTIONS or name in (
                'hair_off', 'hair_on', 'goatee', 'goatee_off', 'fix', 'undo', 'reset'), name)


class PhotoToneTests(unittest.TestCase):
    def test_skin_moves_towards_the_photo_but_only_so_far(self):
        tex = np.full((256, 256, 4), (150, 105, 90, 255), np.uint8)
        out, (d_l, d_c) = skintone.pull_to_tone(tex, REF, (120, 80, 70))
        self.assertLess(int(out[128, 128, :3].sum()), int(tex[128, 128, :3].sum()))
        self.assertLessEqual(abs(d_l), skintone.TONE_MAX[0] + 1e-3)
        far, (d_far, _c) = skintone.pull_to_tone(tex, REF, (20, 20, 20))
        self.assertLessEqual(abs(d_far), skintone.TONE_MAX[0] + 1e-3)
        same, shift = skintone.pull_to_tone(tex, REF, None)
        self.assertEqual(shift, (0.0, 0.0))
        self.assertTrue((same == tex).all())

    def test_photo_step_runs_only_with_a_photo_colour(self):
        tex = np.full((256, 256, 4), (150, 105, 90, 255), np.uint8)
        _rgba, info = skin_match.match_skin(tex, REF)
        self.assertNotIn('photo', info)
        _rgba, info = skin_match.match_skin(tex, REF, photo_rgb=(120, 80, 70))
        self.assertIn('photo', info)


class ViewQualityTests(unittest.TestCase):
    def test_options_and_profiles(self):
        from faceforge import performance, workspace
        self.assertEqual(performance.options({'view_quality': 'nonsense'})['view_quality'], 'best')
        self.assertEqual(set(workspace.VIEW_PROFILES), set(performance.VIEW_QUALITIES))
        fast, best = workspace.VIEW_PROFILES['fast'], workspace.VIEW_PROFILES['best']
        self.assertEqual(fast[1], ())
        self.assertGreater(len(best[1]), 1)
        self.assertGreater(best[2], fast[2])

    def test_gpu_rasterizer_gives_the_same_picture_or_steps_aside(self):
        import os
        from faceforge import gpu_raster, raster
        tri = np.array([[[10, 10], [100, 10], [10, 100]], [[20, 20], [120, 30], [60, 120]]], float)
        depth = np.array([[1, 1, 1], [0.5, 0.5, 0.5]], float)
        cpu = raster.rasterize(tri, 128, 128, depth)
        got = gpu_raster.rasterize(tri, 128, 128, depth)
        if got is None:
            self.skipTest('no graphics card context here')
        ids, bary, z = got
        self.assertGreater(float((ids == cpu[0]).mean()), 0.99)
        self.assertLess(float(np.abs(bary - cpu[1]).mean()), 0.01)
        old = os.environ.get('FACEFORGE_GPU')
        os.environ['FACEFORGE_GPU'] = '0'
        try:
            self.assertIsNone(gpu_raster.rasterize(tri, 128, 128, depth))
        finally:
            os.environ.pop('FACEFORGE_GPU') if old is None else os.environ.__setitem__('FACEFORGE_GPU', old)


class GpuTextureTests(unittest.TestCase):
    def test_interpolation_and_texturing_match_the_cpu(self):
        import os
        from faceforge import gpu_raster, raster
        if gpu_raster.renderer_name() is None:
            self.skipTest('no graphics card context here')
        rng = np.random.default_rng(3)
        tri = np.array([[[10, 10], [100, 10], [10, 100]], [[20, 20], [120, 30], [60, 120]]], float)
        ids, bary, _ = raster.rasterize(tri, 128, 128, np.array([[1, 1, 1], [.5, .5, .5]], float))
        faces = np.array([[0, 1, 2], [1, 2, 3]])
        values = rng.random((4, 3)).astype(np.float32)
        os.environ['FACEFORGE_GPU'] = '0'
        try:
            cpu = raster.interpolate(values, faces, ids, bary)
        finally:
            os.environ.pop('FACEFORGE_GPU')
        gpu = gpu_raster.interpolate(values, faces, ids, bary)
        self.assertLess(float(np.abs(gpu - cpu).max()), 1e-4)
        image = (rng.random((64, 64, 4)) * 255).astype(np.float32)
        uv = np.dstack(np.meshgrid(np.linspace(0.1, 0.9, 128), np.linspace(0.1, 0.9, 128))).astype(np.float32)
        got = gpu_raster.texture_lookup(image, uv)
        want = raster.sample(image, uv * [64, 64])
        self.assertLess(float(np.abs(got - want).max()), 2.0)   # the card filters with 8-bit weights


if __name__ == '__main__':
    unittest.main()
