"""The score of a face, the beard check and their place in the quality report."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from faceforge import face_score, hairmatch, local_cache, quality, quality_center

GOOD = {'skin': 2, 'hair': 4, 'hair_overlap': 0.75, 'shading': 0.95, 'beard_photo': 0.4, 'beard_face': 0.4}
BAD = {'skin': 20, 'hair': 45, 'hair_overlap': 0.0, 'shading': -0.2, 'beard_photo': 0.9, 'beard_face': 0.0}


class ScoreTest(unittest.TestCase):
    def test_range_and_limits(self):
        self.assertEqual(face_score.score(GOOD), 100)
        self.assertEqual(face_score.score(BAD), 0)
        limits = {'skin': 6, 'hair': 16, 'hair_overlap': 0.35, 'shading': 0.6, 'beard_photo': 0.3, 'beard_face': 0.1}
        for part, value in face_score.parts(limits).items():
            self.assertAlmostEqual(value, 50, msg=part)

    def test_never_better_with_a_worse_part(self):
        steps = {'skin': (0, 4, 8, 30), 'hair': (0, 10, 20, 60), 'hair_overlap': (0.9, 0.5, 0.2, 0.0),
                 'shading': (1.0, 0.8, 0.4, -0.5), 'beard_face': (0.4, 0.3, 0.2, 0.0)}
        for key, values in steps.items():
            scores = [face_score.score({**GOOD, key: value}) for value in values]
            self.assertEqual(scores, sorted(scores, reverse=True), key)
            self.assertLess(scores[-1], 75, key)                       # one bad part is not hidden by good ones

    def test_too_little_measured_gives_no_number(self):
        self.assertIsNone(face_score.score(None))
        self.assertIsNone(face_score.score({'skin': 1, 'hair': 2, 'hair_overlap': None}))
        self.assertIsNotNone(face_score.score({'skin': 1, 'hair': 2, 'hair_overlap': 0.5}))    # built before 0.107


class BeardTest(unittest.TestCase):
    def test_issue(self):
        for photo, face, expected in ((0.4, 0.0, ['issue_beard_missing']), (0.0, 0.4, ['issue_beard_extra']),
                                      (0.4, 0.3, []), (0.25, 0.15, []), (0.0, 0.0, []), (0.4, None, [])):
            self.assertEqual(face_score.issues({'beard_photo': photo, 'beard_face': face}), expected, (photo, face))

    def test_both_pictures_are_measured_or_none(self):
        a, b = np.zeros((2, 2, 3), np.uint8), np.ones((2, 2, 3), np.uint8)
        with mock.patch.object(hairmatch, 'photo_features', side_effect=lambda rgb: {'beard': 0.5 if rgb.any() else 0.1}):
            self.assertEqual(face_score.beards(a, b), {'beard_photo': 0.1, 'beard_face': 0.5})
        with mock.patch.object(hairmatch, 'photo_features', side_effect=[{'beard': 0.1}, RuntimeError()]):
            self.assertEqual(face_score.beards(a, b), {'beard_photo': None, 'beard_face': None})


class ReportTest(unittest.TestCase):
    def test_worst_face_first_and_beard_as_a_note(self):
        with tempfile.TemporaryDirectory() as out, mock.patch.object(local_cache, 'FOLDER', Path(out) / 'cache'):
            rows = []
            for pid, values in (('1', GOOD), ('2', {**GOOD, 'beard_face': 0.0}), ('3', {**GOOD, 'skin': 30})):
                (Path(out) / pid / '#Win').mkdir(parents=True)
                (Path(out) / 'minifaces').mkdir(exist_ok=True)
                (Path(out) / f'minifaces/player_{pid}.dds').write_bytes(pid.encode())
                (Path(out) / f'{pid}_info.json').write_text(json.dumps({'measures': values}), encoding='utf-8')
                rows.append({'id': pid, 'name': '', 'out': out})
            for _ in range(2):                                           # the second time from the cache
                found, _count = quality_center.run(rows, analyze=lambda *_: ([], 1))
                self.assertEqual([(f[1], f[2]) for f in found if f[2] != 'qc_score'],
                                 [('warning', 'issue_skin'), ('info', 'issue_beard_missing')])
                scores = [f[3]['n'] for f in found if f[2] == 'qc_score']
                self.assertEqual((len(scores), scores), (3, sorted(scores)))
                self.assertEqual(found[-1][0]['id'], '1')

    def test_check_of_one_face(self):
        rows = quality.face_check('x', GOOD, inspect=lambda *_: {'issues': []})
        self.assertEqual(rows[0], ('qc_score', {'n': 100}))


if __name__ == '__main__':
    unittest.main()
