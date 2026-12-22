import json
import os
import tempfile
import unittest

from faceforge import batch_preset as bp


class BatchPresetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        for pid, adjust in (('1', {'skin_bright': 5}), ('2', {}), ('3', None)):
            os.makedirs(os.path.join(self.out, pid))
            if adjust is not None:
                with open(os.path.join(self.out, f'{pid}_info.json'), 'w', encoding='utf-8') as handle:
                    json.dump({'adjust': adjust}, handle)
        self.rows = [{'id': i, 'out': self.out} for i in ('1', '2', '3', '4')]
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def fake_apply(self, out, pid, **values):
        self.calls.append((pid, values))
        if pid == '2':
            raise RuntimeError('boom')

    def inspect(self, folder, roots=()):
        return {'issues': ['missing texture x'] if folder.endswith('1') else []}

    def test_results_per_face_and_failures_do_not_stop(self):
        seen = []
        results = bp.apply_profile(self.rows, {'skin_bright': 9}, self.fake_apply, self.inspect,
                                   progress=lambda i, n, r: seen.append((i, n)))
        self.assertEqual([r['status'] for r in results], ['ok', 'error', 'skipped', 'skipped'])
        self.assertEqual(results[1]['detail'], 'boom')
        self.assertEqual(results[0]['issues'], ['missing texture x'])
        self.assertEqual(results[0]['previous'], {'skin_bright': 5})
        self.assertEqual(seen, [(1, 4), (2, 4), (3, 4), (4, 4)])
        self.assertEqual(bp.summary(results), {'ok': 1, 'skipped': 2, 'error': 1, 'warnings': 1})
        self.assertEqual([c[0] for c in self.calls], ['1', '2'])

    def test_cancel_skips_the_rest(self):
        flag = []
        results = bp.apply_profile(self.rows[:2], {}, lambda *a, **k: flag.append(1), self.inspect,
                                   cancelled=lambda: len(flag) >= 1)
        self.assertEqual([r['status'] for r in results], ['ok', 'skipped'])
        self.assertEqual(results[1]['detail'], 'cancelled')

    def test_undo_restores_previous_values(self):
        results = bp.apply_profile(self.rows[:1], {'skin_bright': 9}, self.fake_apply, self.inspect)
        self.calls.clear()
        self.assertEqual(bp.undo(results, self.rows, self.fake_apply), ['1'])
        self.assertEqual(self.calls, [('1', {'skin_bright': 5})])


if __name__ == '__main__':
    unittest.main()
