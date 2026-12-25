"""The central quality report: it reuses the single checks, caches per face and changes nothing."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from faceforge import local_cache, quality_center as qc, texts


def entry(status, check, detail='x'):
    return dict(status=status, file='f.ftex', check=check, detail=detail, action='')


class QualityCenterTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name)
        patch = mock.patch.object(local_cache, 'FOLDER', self.out / 'cache')
        patch.start()
        self.addCleanup(patch.stop)
        self.calls = []
        self.answer = []

    def analyze(self, folder, roots):
        self.calls.append(folder)
        return self.answer, 1

    def face(self, pid, name='', info=None, mini=b'picture'):
        (self.out / pid / '#Win').mkdir(parents=True)
        (self.out / pid / '#Win/face.fpk').write_bytes(b'1')
        if info is not None:
            (self.out / f'{pid}_info.json').write_text(json.dumps(info), encoding='utf-8')
        if mini:
            (self.out / 'minifaces').mkdir(exist_ok=True)
            (self.out / f'minifaces/player_{pid}.dds').write_bytes(mini + pid.encode())
        return {'id': pid, 'name': name, 'out': str(self.out)}

    def codes(self, rows, **options):
        found, count = qc.run(rows, analyze=self.analyze, **options)
        self.assertEqual(count, len(rows))
        return [(item[0]['id'], item[1], item[2], item[4]) for item in found]

    def test_a_good_face_has_no_findings(self):
        self.answer = [entry('OK', 'native'), entry('INFO', 'miniface')]
        self.assertEqual(self.codes([self.face('1', info={'measures': {}})]), [])

    def test_files_textures_comparison_and_hints_errors_first(self):
        self.answer = [entry('WARNING', 'texture'), entry('ERROR', 'native', 'missing face_high.fmdl')]
        info = {'measures': {'hair_overlap': 0.1}, 'check': {'hints': ['hair_unsure', 'mouth_open']}}
        self.assertEqual(self.codes([self.face('1', info=info)]), [
            ('1', 'error', 'qc_files', 'rebuild'), ('1', 'warning', 'qc_texture', 'rebuild'),
            ('1', 'warning', 'issue_hair_shape', 'look'), ('1', 'info', 'hint_hair_unsure', 'look'), ('1', 'info', 'hint_mouth_open', 'look')])

    def test_assignments_and_minifaces(self):
        rows = [self.face('1', 'Jo', mini=None), self.face('2', 'jo')]
        found = self.codes(rows, teams={'2': {}})
        self.assertIn(('1', 'info', 'mc_missing', 'mini'), found)
        self.assertIn(('1', 'warning', 'qc_noteam', 'team'), found)
        self.assertNotIn(('2', 'warning', 'qc_noteam', 'team'), found)
        self.assertEqual(sum(f[2] == 'qc_samename' for f in found), 2)

    def test_export_target_is_checked_without_reading_the_faces_again(self):
        rows = [self.face('1')]
        inside = str(self.out / '1')
        self.assertIn(('1', 'error', 'ec_inside', 'export'), self.codes(rows, export=(inside, 'C', lambda _: '')))
        self.assertEqual(self.codes(rows, export=(str(self.out / 'export'), 'C', lambda _: '')), [])

    def test_an_unchanged_face_is_not_read_again_and_nothing_is_written_to_it(self):
        rows = [self.face('1')]
        before = qc.signature(rows[0])
        self.codes(rows)
        self.codes(rows)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(qc.signature(rows[0]), before)
        (self.out / '1/#Win/face.fpk').write_bytes(b'changed')
        self.codes(rows)
        self.assertEqual(len(self.calls), 2)

    def test_broken_meshes_are_found(self):
        import numpy as np
        from types import SimpleNamespace as S
        good = S(model='face_high.fmdl', name='a', pos=np.zeros((3, 3)), uv=np.zeros((3, 2)), faces=[[0, 1, 2]])
        nan = S(model='face_high.fmdl', name='b', pos=np.full((3, 3), np.nan), uv=None, faces=[[0, 1, 2]])
        out = S(model='hair_high.fmdl', name='c', pos=np.zeros((3, 3)), uv=None, faces=[[0, 1, 3]])
        self.assertEqual(qc.mesh_problems(S(parts=[good, nan, out])), ['face_high.fmdl: b', 'hair_high.fmdl: c'])

    def test_cancel_stops_before_the_next_face(self):
        found, count = qc.run([self.face('1')], cancelled=lambda: True, analyze=self.analyze)
        self.assertEqual((found, count, self.calls), ([], 0, []))

    def test_every_code_has_a_text_in_every_language(self):
        keys = [k for k in texts.T if k.startswith('qc_')]
        self.assertGreater(len(keys), 20)
        folder = Path(__file__).resolve().parents[1] / 'lang'
        for path in folder.glob('*.json'):
            data = json.loads(path.read_text(encoding='utf-8'))
            for key in keys:
                self.assertIn(key, data, path.name)
            self.assertIn('{faces}', data['qc_summary'], path.name)


if __name__ == '__main__':
    unittest.main()
