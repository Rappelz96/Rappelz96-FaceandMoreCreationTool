import os
import tempfile
import unittest
from faceforge import pages


def make_face(root, pid, mtime):
    folder = os.path.join(root, pid, '#Win')
    os.makedirs(folder)
    path = os.path.join(folder, 'face.fpk')
    open(path, 'wb').write(b'x')
    os.utime(path, (mtime, mtime))


class DashboardTests(unittest.TestCase):
    def test_recent_faces_newest_first_and_limited(self):
        with tempfile.TemporaryDirectory() as root:
            for pid, t in (('1', 1000), ('2', 3000), ('3', 2000), ('4', 4000)):
                make_face(root, pid, t)
            os.makedirs(os.path.join(root, '9'))          # no face.fpk: not a built face
            found = pages.recent_faces(root, limit=3)
            self.assertEqual([row['id'] for row, _ in found], ['4', '2', '3'])

    def test_recent_projects_skips_errors_and_sorts(self):
        rows = {'a': (None, {'name': 'A', 'modified': '2026-01-01T10:00'}),
                'b': (None, {'name': 'B', 'modified': '2026-02-01T10:00'}),
                'c': (None, {'name': 'C', 'modified': '', 'error': 'broken'})}
        self.assertEqual([p for p, _ in pages.recent_projects(rows)], ['b', 'a'])

    def test_diagnostics(self):
        with tempfile.TemporaryDirectory() as root:
            facts = pages.diagnostics(root, root, os.path.join(root, 'missing.task'))
            self.assertFalse(facts['model'])
            self.assertGreater(facts['free_gb'], 0)
            self.assertIsNone(pages.diagnostics(root, os.path.join(root, 'nope', 'nope'), 'x')['free_gb'])


if __name__ == '__main__':
    unittest.main()
