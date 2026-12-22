import os
import tempfile
import unittest
from faceforge.export_check import check_export


def fake_inspect(issues):
    return lambda folder, roots=(): {'id': os.path.basename(folder), 'path': folder, 'issues': list(issues.get(os.path.basename(folder), []))}


def make_face(root, pid):
    os.makedirs(os.path.join(root, pid, '#Win'))
    with open(os.path.join(root, pid, '#Win', 'face.fpk'), 'wb') as handle:
        handle.write(b'x')


class ExportCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src, self.dst = os.path.join(self.tmp.name, 'src'), os.path.join(self.tmp.name, 'dst')
        os.makedirs(self.dst)
        for pid in ('111', '222'):
            make_face(self.src, pid)

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self, *ids):
        return [{'id': i, 'out': self.src} for i in ids]

    def codes(self, findings):
        return sorted((level, code) for level, code, _ in findings)

    def test_clean_export_has_no_findings_and_lists_targets(self):
        findings, targets = check_export(self.rows('111', '222'), self.dst, inspect=fake_inspect({}))
        self.assertEqual(findings, [])
        self.assertEqual([os.path.basename(t) for t in targets], ['111', '222'])

    def test_face_issue_is_an_error(self):
        findings, _ = check_export(self.rows('111'), self.dst, inspect=fake_inspect({'111': ['missing texture 111/face_nrm.ftex']}))
        self.assertEqual(self.codes(findings), [('error', 'face_issue')])

    def test_duplicate_and_invalid_id(self):
        findings, _ = check_export(self.rows('111', '111', 'abc'), self.dst, inspect=fake_inspect({}))
        self.assertEqual(self.codes(findings), [('error', 'duplicate'), ('error', 'invalid_id')])

    def test_existing_target_error_or_warning(self):
        os.makedirs(os.path.join(self.dst, '111'))
        self.assertEqual(self.codes(check_export(self.rows('111'), self.dst, inspect=fake_inspect({}))[0]), [('error', 'exists')])
        self.assertEqual(self.codes(check_export(self.rows('111'), self.dst, replace=True, inspect=fake_inspect({}))[0]), [('warning', 'replace')])

    def test_target_inside_source_face(self):
        findings, _ = check_export(self.rows('111'), os.path.join(self.src, '111'), layout='D', inspect=fake_inspect({}))
        self.assertIn(('error', 'inside'), self.codes(findings))

    def test_unwritable_destination(self):
        findings, _ = check_export(self.rows('111'), os.path.join(self.tmp.name, 'src', '111', '#Win', 'face.fpk', 'x'), inspect=fake_inspect({}))
        self.assertIn(('error', 'no_write'), self.codes(findings))

    def test_zip_checks_faces_not_targets(self):
        findings, targets = check_export(self.rows('111'), os.path.join(self.dst, 'a.zip'), as_zip=True,
                                         inspect=fake_inspect({'111': ['broken']}))
        self.assertEqual(self.codes(findings), [('error', 'face_issue')])
        self.assertEqual(targets, [])

    def test_nothing_is_written(self):
        before = sorted(os.listdir(self.dst))
        check_export(self.rows('111'), os.path.join(self.dst, 'new', 'deeper'), inspect=fake_inspect({}))
        self.assertEqual(sorted(os.listdir(self.dst)), before)


if __name__ == '__main__':
    unittest.main()
