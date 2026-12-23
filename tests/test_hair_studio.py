import tempfile
import unittest
from pathlib import Path

import numpy as np

from faceforge import hair_presets, hair_studio


def record(pid, types=('short',), top=0.1, **extra):
    return dict(id=pid, key=pid, path=pid, compatible=True, models=['hair_high.fmdl'], types=list(types),
                colour=[40, 30, 20], hair_features={'top': top}, **extra)


class StyleTests(unittest.TestCase):
    def test_only_usable_donors_with_filters_and_sorting(self):
        rows = [record('2', top=0.3), record('10', ('long',), top=0.1), dict(record('3'), compatible=False), record('7')]
        self.assertEqual([r['id'] for r in hair_studio.styles(rows, own_id='7')], ['2', '10'])
        self.assertEqual([r['id'] for r in hair_studio.styles(rows, category='long')], ['10'])
        self.assertEqual([r['id'] for r in hair_studio.styles(rows, sort='length')], ['7', '10', '2'])
        preferences = {'10': {'favorite': True}}
        self.assertEqual([r['id'] for r in hair_studio.styles(rows, preferences=preferences, favourites=True)], ['10'])


class TuneTests(unittest.TestCase):
    def test_defaults_change_nothing_and_alpha_is_kept(self):
        texture = np.random.default_rng(1).integers(0, 255, (8, 8, 4)).astype(np.float32)
        self.assertIs(hair_studio.tune(texture, None), texture)
        for adjust in (dict(brightness=130), dict(saturation=0), dict(hue=90), dict(contrast=60)):
            out = hair_studio.tune(texture, adjust)
            self.assertTrue(np.array_equal(out[..., 3], texture[..., 3]), adjust)
            self.assertFalse(np.array_equal(out[..., :3], texture[..., :3]), adjust)

    def test_values_stay_inside_their_limits(self):
        self.assertEqual(hair_studio.clean_move(dict(dy=99, scale=1))['dy'], 5)
        self.assertEqual(hair_studio.clean_move(dict(scale=1))['scale'], 95)
        self.assertIsNone(hair_studio.clean_adjust({'brightness': 'x'}))

    def test_undo_and_redo(self):
        history = hair_studio.History()
        history.add(dict(donor='1'))
        history.add(dict(donor='2'))
        self.assertEqual(history.step(-1)['donor'], '1')
        self.assertEqual(history.step(1)['donor'], '2')


class PresetFileTests(unittest.TestCase):
    def test_extras_rename_duplicate_import_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path, out = Path(folder) / 'p.json', Path(folder) / 'out.json'
            hair_presets.save('a', '5', path=path, move=dict(dy=3), adjust=dict(hue=20), beard=True,
                              beard_colour=(1, 2, 3))
            hair_presets.copy('a', 'b', path=path)
            hair_presets.copy('b', 'c', path=path, move=True)
            self.assertEqual(sorted(hair_presets.load(path)), ['a', 'c'])
            with self.assertRaises(hair_presets.PresetError):
                hair_presets.copy('a', 'c', path=path)
            self.assertEqual(hair_presets.export_file(out, path=path), 2)
            other = Path(folder) / 'other.json'
            hair_presets.save('a', '9', path=other)
            self.assertEqual(hair_presets.import_file(out, path=other), 2)
            items = hair_presets.load(other)
            self.assertEqual((items['a']['donor'], items['a 2']['move']['dy']), ('9', 3))


if __name__ == '__main__':
    unittest.main()
