"""Improve automatically: what is tried, what counts as better, and that the finished face is never touched."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image

from faceforge import hair_beard, hairmatch, refine
from tools import photo2face

GOOD = {'skin': 2, 'hair': 4, 'hair_overlap': 0.75, 'shading': 0.95, 'beard_photo': 0.4, 'beard_face': 0.4}
NO_BEARD = {**GOOD, 'beard_face': 0.0}
NOW = {'hair_dir': 'donor', 'recolour': True, 'colour': None, 'donor_beard': 'auto', 'beard_from': None,
       'beard_part': None, 'geometry_light': False}


def result(measures, likeness=None):
    return {'measures': measures, 'likeness': likeness}


class ChangesTest(unittest.TestCase):
    def test_a_good_face_is_left_alone(self):
        self.assertEqual(refine.changes(GOOD, {'colour': (80, 58, 40)}, NOW, ['a']), [])

    def test_missing_beard(self):
        found = refine.changes(NO_BEARD, {}, NOW, ['a', 'b', 'c'])
        self.assertEqual([c.get('beard_from', c['donor_beard']) for _, c in found], ['yes', 'a', 'b'])
        found = refine.changes(NO_BEARD, {}, {**NOW, 'beard_from': 'a'}, ['a', 'b', 'c'])
        self.assertEqual([c['beard_from'] for _, c in found], ['b', 'c'])        # not the one in use

    def test_surplus_beard(self):
        extra = {**GOOD, 'beard_photo': 0.0}
        self.assertEqual(refine.changes(extra, {}, NOW), [
            ('beard', {'donor_beard': 'no', 'beard_from': None, 'beard_part': None})])
        self.assertEqual(refine.changes(extra, {}, {**NOW, 'donor_beard': 'no'}), [])

    def test_hair_colour_and_light(self):
        bad = {**GOOD, 'hair': 30, 'skin': 12}
        found = refine.changes(bad, {'colour': (80, 58, 40)}, {**NOW, 'colour': 'braun'})
        self.assertEqual(found[0], ('hair', {'recolour': True, 'colour': None}))
        self.assertEqual(len([g for g, _ in found if g == 'hair']), 3)
        self.assertNotIn('braun', [c.get('colour') for _, c in found])
        self.assertEqual(found[-1], ('light', {'geometry_light': True}))
        self.assertEqual(refine.near_colours((80, 58, 40))[0], 'braun')
        self.assertFalse([g for g, _ in refine.changes(bad, {'colour': (1, 1, 1)}, {**NOW, 'hair_dir': 'bald'}) if g == 'hair'])


class BetterTest(unittest.TestCase):
    def test_only_a_clear_gain_counts(self):
        before = result(NO_BEARD, 0.8)
        self.assertGreater(refine.better(before, result(GOOD, 0.8)), refine.MARGIN)
        self.assertEqual(refine.better(before, before), 0)
        self.assertEqual(refine.better(result(GOOD), result(NO_BEARD)), 0)
        self.assertEqual(refine.better(before, result(GOOD, 0.7)), 0)                    # looks less alike
        self.assertEqual(refine.better(before, result({**GOOD, 'skin': 7})), 0)          # a new problem
        self.assertEqual(refine.better(before, result({**GOOD, 'skin': None})), 0)       # not comparable
        self.assertEqual(refine.better(before, result(None)), 0)


class RunTest(unittest.TestCase):
    def build(self, settings):
        """A pretended build: the beard donor 'b' and the colour 'braun' fit the photo."""
        self.built += settings
        out = []
        for one in settings:
            if one['donor_beard'] == 'yes':
                out.append(None)                                                          # a failed try
                continue
            out.append(result({**GOOD, 'beard_face': 0.4 if one['beard_from'] == 'b' else 0.0,
                               'hair': 4 if one['colour'] == 'braun' else 30}))
        return out

    def test_the_best_changes_are_combined_and_come_first(self):
        self.built = []
        first, good = refine.run(NOW, self.build, {'colour': (80, 58, 40)}, ['a', 'b'])
        self.assertEqual(first['measures']['hair'], 30)
        self.assertEqual((good[0][0]['beard_from'], good[0][0]['colour']), ('b', 'braun'))
        self.assertEqual(len(good), 3)
        self.assertEqual(self.built[0], NOW)
        self.assertLessEqual(len(self.built), 9)

    def test_nothing_measured(self):
        self.assertEqual(refine.run(NOW, lambda s: [None] * len(s), {}), (None, []))


class FaceStaysTest(unittest.TestCase):
    def test_only_the_note_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / '9' / '#Win').mkdir(parents=True)
            (out / '9' / '#Win' / 'face.fpk').write_bytes(b'face')
            (out / '_original' / '9').mkdir(parents=True)
            (out / '_original' / '9' / 'head-fit.zip').write_bytes(b'fit')
            (out / '9_info.json').write_text(json.dumps({'id': '9', 'variants': [1]}), encoding='utf-8')
            Image.new('RGB', (4, 4)).save(out / 'photo.png')

            def build_all(jobs):
                for job in jobs:
                    root = Path(job['out_root'])
                    self.assertNotIn(out, (root, *root.parents))
                    self.assertTrue((root / '_original' / '9' / 'head-fit.zip').is_file())
                    values = GOOD if job['beard_from'] else NO_BEARD
                    (root / '9_info.json').write_text(json.dumps({'measures': values, 'hair': 'h'}), encoding='utf-8')
                    (root / '9_vorschau.png').write_bytes(b'picture')
                    yield 'log\n', None
            beards = ('full', [('5', [os.path.join(folder, '5')])])
            with mock.patch.object(photo2face, 'build_all', build_all), \
                    mock.patch.object(photo2face, 'load_photo', return_value=Image.new('RGB', (4, 4))), \
                    mock.patch.object(hairmatch, 'photo_features', return_value={}), \
                    mock.patch.object(hair_beard, 'select_for_photo', return_value=beards), \
                    mock.patch.object(hair_beard, 'skin_layout'), mock.patch.object(hair_beard, 'fits', return_value=True):
                photo2face.refine_face(SimpleNamespace(out=folder, id='9', photo=str(out / 'photo.png')),
                                       lambda root, hair, render: dict(NOW, out_root=root, base_dir='b'), 'h')
            info = json.loads((out / '9_info.json').read_text(encoding='utf-8'))
            self.assertEqual((out / '9' / '#Win' / 'face.fpk').read_bytes(), b'face')
            self.assertEqual(info['variants'], [1])
            self.assertEqual([bool(r['change']) for r in info['refined']], [False, True])
            self.assertTrue(all(os.path.isfile(r['preview']) for r in info['refined']))


if __name__ == '__main__':
    unittest.main()
