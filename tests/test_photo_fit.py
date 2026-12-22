import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from faceforge import photo_compare as pc


def _landmarks(widen=1.0, shift=0.0):
    """A synthetic landmark set: every index on a plain oval, face width scaled by `widen`."""
    t = np.linspace(0, 2 * np.pi, 478, endpoint=False)
    L = np.zeros((478, 3), np.float32)
    L[:, 0] = 200 + 100 * np.cos(t) * widen + shift
    L[:, 1] = 200 + 150 * np.sin(t)
    return L


class FitTests(unittest.TestCase):
    def test_the_same_head_fits_and_a_much_wider_one_does_not(self):
        diff, fit = pc.measure(_landmarks(), _landmarks(shift=30))      # only shifted: the similarity fit removes it
        self.assertLess(fit, 1.0)
        self.assertEqual(pc.verdict(fit), 'good')
        _diff, bad = pc.measure(_landmarks(), _landmarks(widen=1.5))
        self.assertGreater(bad, pc.WEAK)
        self.assertEqual(pc.verdict(bad), 'weak')

    def test_bone_structure_is_measured_apart_from_the_rest(self):
        self.assertEqual(set(pc.STRUCTURE), {'cheek', 'forehead', 'chin', 'chin_h', 'forehead_h', 'bridge'})
        self.assertTrue(set(pc.STRUCTURE) <= {name for name, _pair in pc.METRICS})
        diff, _fit = pc.measure(_landmarks(), _landmarks())
        self.assertAlmostEqual(pc.structure_fit(diff), 0.0, places=3)
        diff = {name: 0.0 for name, _pair in pc.METRICS}
        diff['width'] = 30.0                                    # not part of the bone structure
        self.assertEqual(pc.structure_fit(diff), 0.0)
        diff['cheek'] = 10.0
        self.assertAlmostEqual(pc.structure_fit(diff), 10.0 / np.sqrt(6), places=6)

    def test_verdict_limits(self):
        self.assertEqual([pc.verdict(v) for v in (0, pc.GOOD, pc.GOOD + 0.1, pc.WEAK, pc.WEAK + 0.1)],
                         ['good', 'good', 'medium', 'medium', 'weak'])

    def test_ranking_puts_the_best_fit_first_and_skips_unreadable_heads(self):
        shapes = {'a': 1.4, 'b': 1.0, 'c': 1.15}

        def detect(image):
            return _landmarks(widen=float(np.asarray(image)[0, 0, 0]) / 100)
        with mock.patch.object(pc, 'load_photo', return_value=np.zeros((4, 4, 3), np.uint8)), \
                mock.patch.object(pc.landmarks, 'detect_any', return_value=_landmarks()), \
                mock.patch.object(pc, 'render_front', side_effect=lambda d, s=0: (
                    (_ for _ in ()).throw(OSError('x')) if d == 'bad' else
                    np.full((4, 4, 3), int(shapes[d] * 100), np.uint8))), \
                mock.patch.object(pc.landmarks, 'detect', side_effect=detect):
            rows = pc.rank_heads('photo.png', [(0.0, 'a'), (0.0, 'bad'), (0.0, 'b'), (0.0, 'c')])
        self.assertEqual([r[1] for r in rows], ['b', 'c', 'a'])
        self.assertLess(rows[0][2], rows[-1][2])

    def test_skin_tone_distance_counts_in_the_score(self):
        with mock.patch.object(pc, 'load_photo', return_value=np.zeros((4, 4, 3), np.uint8)), \
                mock.patch.object(pc.landmarks, 'detect_any', return_value=_landmarks()), \
                mock.patch.object(pc, 'render_front', return_value=np.zeros((4, 4, 3), np.uint8)), \
                mock.patch.object(pc.landmarks, 'detect', return_value=_landmarks()):
            rows = pc.rank_heads('photo.png', [(20.0, 'far'), (1.0, 'near')])
        self.assertEqual([r[1] for r in rows], ['near', 'far'])

    def test_candidates_fall_back_to_the_faces_next_to_the_folder_nearest_in_skin_tone_first(self):
        tone = {'111': 22.0, '333': 3.0, '444': 9.0}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('111', '222', '333', '444', '555'):
                (root / name / '#Win').mkdir(parents=True)
                (root / name / '#Win' / 'face.fpk').write_bytes(b'x')
            (root / 'notes').mkdir()

            def distance(skin, folder):
                return tone[Path(folder).name]          # '555' has no readable skin: it raises KeyError and is left out
            with mock.patch('faceforge.hairmatch.INDEX', str(root / 'missing.json')), \
                    mock.patch.object(pc, 'load_photo', return_value=np.zeros((4, 4, 3), np.uint8)), \
                    mock.patch('faceforge.hairmatch.photo_features', return_value={'skin': [100, 70, 60]}), \
                    mock.patch.object(pc, 'skin_distance', side_effect=distance):
                found = pc.candidate_heads('p.png', 2, exclude=[root / '222'], folder=root)
                self.assertEqual([(d, Path(f).name) for d, f in found], [(3.0, '333'), (9.0, '444')])
                with self.assertRaises(pc.CompareError):
                    pc.candidate_heads('p.png', 5)
            with mock.patch('faceforge.hairmatch.INDEX', str(root / 'missing.json')), \
                    mock.patch.object(pc, 'load_photo', return_value=np.zeros((4, 4, 3), np.uint8)), \
                    mock.patch('faceforge.hairmatch.photo_features', return_value=None):
                found = pc.candidate_heads('p.png', 5, exclude=[root / '222'], folder=root)    # no skin colour in the photo
                self.assertEqual([Path(f).name for _d, f in found], ['111', '333', '444', '555'])


class UseHeadTests(unittest.TestCase):
    def _window(self, head):
        from faceforge import photo_compare_ui as ui
        window = object.__new__(ui.PhotoCompareWindow)
        window.t = lambda key, **kw: key + str(kw)
        window.result = {'head': head}
        window.report = mock.Mock()
        return ui, window

    def test_the_shown_head_is_handed_to_the_main_window(self):
        ui, window = self._window('C:/faces/203206')
        calls = []
        with mock.patch.object(ui, 'use_head', lambda folder: calls.append(folder) or '203206'):
            window.use_shown_head()
        self.assertEqual(calls, ['C:/faces/203206'])
        self.assertIn('203206', window.report.configure.call_args.kwargs['text'])

    def test_nothing_happens_without_a_head_or_without_the_main_window(self):
        ui, window = self._window(None)
        with mock.patch.object(ui, 'use_head', mock.Mock()) as hook:
            window.use_shown_head()
            self.assertFalse(hook.called)
        ui, window = self._window('x')
        with mock.patch.object(ui, 'use_head', None):
            window.use_shown_head()
        self.assertFalse(window.report.configure.called)

    def test_an_error_of_the_main_window_is_shown_not_raised(self):
        ui, window = self._window('x')
        with mock.patch.object(ui, 'use_head', mock.Mock(side_effect=OSError('disk'))):
            window.use_shown_head()
        self.assertIn('disk', window.report.configure.call_args.kwargs['text'])
