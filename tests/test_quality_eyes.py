"""The one repair of the quality report: eyeballs that were left behind, with backup and undo."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from faceforge import quality_center as qc
from tests.test_eye_follow import diff, head


class Archive(dict):
    """face.fpk stand-in: the file holds face_diff.bin only."""

    @classmethod
    def from_bytes(cls, data):
        return cls({'face_diff.bin': data})

    def set(self, name, data):
        self[name] = data

    def to_bytes(self):
        return self['face_diff.bin']


class EyeRepairTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.base, self.fpk = root / 'donor', root / '7' / '#Win' / 'face.fpk'
        for path in (self.base / '#Win' / 'face.fpk', self.fpk):
            path.parent.mkdir(parents=True)
            path.write_bytes(diff())
        (root / '7_info.json').write_text(json.dumps({'base': str(self.base)}), encoding='utf-8')
        self.row = {'id': '7', 'out': str(root)}
        self.shift = -0.0063
        for name, value in (('Fpk', Archive),
                            ('Head', lambda path: head() if str(path) == str(self.base) else head(self.shift))):
            patch = mock.patch.object(qc, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_repair_once_with_backup_and_undo(self):
        state, millimetres, _ = qc.eye_state(qc.Head(self.fpk), str(self.fpk.parent.parent), str(self.base))
        self.assertEqual(state, 'apart')
        self.assertAlmostEqual(millimetres, 6.3)
        path, backup = qc.repair_eyes(self.row)
        self.assertEqual(Path(backup).read_bytes(), diff())
        self.assertNotEqual(self.fpk.read_bytes(), diff())
        self.assertEqual((self.base / '#Win' / 'face.fpk').read_bytes(), diff())
        self.assertIsNone(qc.repair_eyes(self.row))                 # a second time changes nothing
        qc.undo(path, backup)
        self.assertEqual(self.fpk.read_bytes(), diff())

    def test_unmoved_lids_and_missing_lines(self):
        self.shift = 0.0
        self.assertIsNone(qc.repair_eyes(self.row))
        with mock.patch.object(qc, 'Head', lambda path: SimpleNamespace(parts=[])):
            self.assertEqual(qc.eye_state(qc.Head(''), str(self.fpk.parent.parent), str(self.base))[0], 'unknown')


if __name__ == '__main__':
    unittest.main()
