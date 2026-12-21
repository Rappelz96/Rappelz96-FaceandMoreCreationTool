import tempfile
import unittest
from pathlib import Path

from faceforge.delivery import export_player


class ExportLayoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.source = root / 'out'
        (self.source / '125831' / '#Win').mkdir(parents=True)
        (self.source / '125831' / '#Win' / 'face.fpk').write_bytes(b'fpk')
        self.dest = root / 'export'

    def tearDown(self):
        self.tmp.cleanup()

    def target(self, layout):
        return export_player(self.source, self.dest, '125831', 'Güven Yalçın', layout)

    def test_layouts(self):
        real = Path('Asset/model/character/face/real/125831')
        expected = {'A': real, 'C': Path('125831'), 'D': Path('125831') / real}
        for layout in 'ACD':
            with self.subTest(layout=layout):
                target = self.target(layout)
                self.assertEqual(target, self.dest / expected[layout])
                self.assertEqual((target / '#Win' / 'face.fpk').read_bytes(), b'fpk')

    def test_layout_b_keeps_name_folder(self):
        target = self.target('B')
        self.assertEqual(target.relative_to(self.dest).parts[1:],
                         ('Asset', 'model', 'character', 'face', 'real', '125831'))
        self.assertTrue(target.relative_to(self.dest).parts[0].endswith('_125831'))

    def test_layout_d_outer_folder_is_only_the_id(self):
        target = self.target('D')
        self.assertEqual(target.relative_to(self.dest).parts[0], '125831')

    def test_rejects_non_numeric_id(self):
        with self.assertRaises(ValueError):
            export_player(self.source, self.dest, 'abc', layout='D')


if __name__ == '__main__':
    unittest.main()
