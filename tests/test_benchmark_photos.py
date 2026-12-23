import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import benchmark_photos as bp


def entry(name, **values):
    full = {'likeness': 0.8, 'skin': 2.0, 'hair': 3.0, 'iris': 5.0, 'shape': 1.0}
    full.update(values)
    return {'name': name, 'ok': True, 'values': full, 'base': '1', 'hair': '2', 'seconds': 3,
            'options': ['--hair', 'auto']}


class BenchmarkPhotoTests(unittest.TestCase):
    def test_photos_are_found_with_unique_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, 'a'), Path(tmp, 'b')
            for p in (a / 'x.png', a / 'notes.txt', a / '_vorschau.png', b / 'x.jpg'):
                p.parent.mkdir(exist_ok=True)
                p.write_bytes(b'')
            self.assertEqual([n for n, _ in bp.find_photos([a, b])], ['x', 'x_2'])

    def test_weaknesses_name_each_far_value(self):
        self.assertEqual(bp.weaknesses(entry('a')), [])
        text = ' '.join(bp.weaknesses(entry('a', skin=20.0, hair=30.0)))
        self.assertIn('Hautfarbe', text)
        self.assertIn('Haarfarbe', text)

    def test_ranking_direction_and_change(self):
        a, b = entry('a', likeness=0.9, skin=9.0), entry('b', likeness=0.7, skin=1.0)
        self.assertEqual(bp.ranking([a, b], 'likeness', True)[0][1], 'a')
        self.assertEqual(bp.ranking([a, b], 'skin', False)[0][1], 'b')
        self.assertIn('besser', bp.change(b, a, 'skin', False))
        self.assertIn('schlechter', bp.change(b, a, 'likeness', True))
        self.assertEqual(bp.change(a, None, 'skin', False), '')

    def test_report_keeps_failed_photos(self):
        page = bp.html_report([entry('gut'), {'name': '<kaputt>', 'ok': False, 'error': 'kein Gesicht'}])
        self.assertIn('kein Gesicht', page)
        self.assertIn('&lt;kaputt&gt;', page)
        self.assertNotIn('<kaputt>', page)

    def test_failing_photo_is_logged_and_others_continue(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in ('a.png', 'b.png'):
                Path(tmp, n).write_bytes(n.encode())
            with mock.patch.object(bp.subprocess, 'run', return_value=mock.Mock(returncode=1)):
                code = bp.main(['--out', str(Path(tmp, 'out')), '--photos', tmp, '--faces', tmp])
            self.assertEqual(code, 1)
            data = json.loads(Path(tmp, 'out', 'results.json').read_text(encoding='utf-8'))
            self.assertEqual([r['ok'] for r in data['results']], [False, False])


if __name__ == '__main__':
    unittest.main()
