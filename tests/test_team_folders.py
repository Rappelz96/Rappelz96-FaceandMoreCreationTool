import json
import tempfile
import unittest
from pathlib import Path

from faceforge import team_folders
from faceforge.delivery import export_player, export_zip
from zipfile import ZipFile


class TeamFoldersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.file = str(self.root / 'Data' / 'face-teams.json')

    def tearDown(self):
        self.tmp.cleanup()

    def test_assign_load_and_remove(self):
        team_folders.assign(self.file, ['125831', '203189', 'abc'], '101', 'Kasımpaşa SK')
        teams = team_folders.load(self.file)
        self.assertEqual(set(teams), {'125831', '203189'})
        self.assertEqual(teams['125831'], {'id': '101', 'name': 'Kasımpaşa SK'})
        team_folders.assign(self.file, ['203189'])
        self.assertEqual(set(team_folders.load(self.file)), {'125831'})

    def test_rejects_bad_team_id(self):
        for bad in ('12a', '1' * 13, '١٢'):
            with self.assertRaises(ValueError):
                team_folders.assign(self.file, ['1'], bad, 'X')
        self.assertTrue(team_folders.valid_team_id(''))

    def test_broken_file_is_empty(self):
        Path(self.file).parent.mkdir(parents=True)
        Path(self.file).write_text('{broken', encoding='utf-8')
        self.assertEqual(team_folders.load(self.file), {})
        Path(self.file).write_text(json.dumps({'5': {'id': 'x1', 'name': 'A'}, '6': 'no'}), encoding='utf-8')
        self.assertEqual(team_folders.load(self.file), {})

    def test_an_old_folder_stays_in_use_until_a_new_one_exists(self):
        import os, tempfile
        entry = {'id': '12', 'name': 'Lok Leipzig'}
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(team_folders.place(root, entry), 'Lok Leipzig')
            os.mkdir(os.path.join(root, '12_Lok_Leipzig'))
            self.assertEqual(team_folders.place(root, entry), '12_Lok_Leipzig')
            os.mkdir(os.path.join(root, 'Lok Leipzig'))
            self.assertEqual(team_folders.place(root, entry), 'Lok Leipzig')

    def test_folder_and_label(self):
        self.assertEqual(team_folders.folder({'id': '101', 'name': 'Kasımpaşa SK'}), 'Kasımpaşa SK')
        self.assertEqual(team_folders.folder({'id': '101', 'name': ''}), '101')
        self.assertEqual(team_folders.folder({'id': '', 'name': 'F.C. Hansa Rostock'}), 'F.C. Hansa Rostock')
        self.assertEqual(team_folders.folder({'id': '', 'name': '..'}), '')
        self.assertEqual(team_folders.folder(None), '')
        self.assertEqual(team_folders.folder({'id': '', 'name': 'a/b:c*'}), 'a b c')
        self.assertEqual(team_folders.label({'id': '101', 'name': 'Kasımpaşa SK'}), '101 Kasımpaşa SK')

    def test_known_sorted_by_team_id(self):
        teams = {'1': {'id': '20', 'name': 'B'}, '2': {'id': '3', 'name': 'A'},
                 '3': {'id': '', 'name': 'Z'}, '4': {'id': '3', 'name': 'A'}}
        self.assertEqual(team_folders.known(teams), [('3', 'A'), ('20', 'B'), ('', 'Z')])


class GroupedExportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.source = root / 'out'
        for pid in ('125831', '203189'):
            (self.source / pid / '#Win').mkdir(parents=True)
            (self.source / pid / '#Win' / 'face.fpk').write_bytes(pid.encode())
        self.dest = root / 'export'

    def tearDown(self):
        self.tmp.cleanup()

    def test_group_folder_before_layout(self):
        target = export_player(self.source, self.dest, '125831', layout='D', group='101_Kasimpasa')
        self.assertEqual(target.relative_to(self.dest).parts[:3], ('101_Kasimpasa', '125831', 'Asset'))

    def test_without_group_unchanged(self):
        self.assertEqual(export_player(self.source, self.dest, '125831', layout='C'), self.dest / '125831')

    def test_rejects_unsafe_group(self):
        for bad in ('..', 'a/b', 'c:'):
            with self.assertRaises(ValueError):
                export_player(self.source, self.dest, '125831', layout='C', group=bad)

    def test_zip_uses_groups(self):
        rows = [{'out': str(self.source), 'id': '125831', 'group': '101_A'},
                {'out': str(self.source), 'id': '203189'}]
        archive = export_zip(rows, self.dest.with_suffix('.zip'))
        names = ZipFile(archive).namelist()
        self.assertIn('101_A/Asset/model/character/face/real/125831/#Win/face.fpk', names)
        self.assertIn('Asset/model/character/face/real/203189/#Win/face.fpk', names)


if __name__ == '__main__':
    unittest.main()
