"""The face pack ready to share, and taking over teams from a player list."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from zipfile import ZipFile

from PIL import Image

from faceforge import facepack, squad_list
from faceforge.pack_zip import import_pack


class PackTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.rows = [self.face('12', 'Jörg Müller'), self.face('7', 'Al Roe', mini=False, picture=False)]

    def face(self, pid, name, mini=True, picture=True):
        out = self.root / 'out'
        for file in ('#Win/face.fpk', '#Win/face.fpkd', 'sourceimages/#windx11/face_bsm_alp.ftex',
                     'FaceForge-backups/face.fpk.1.bak', 'FaceForge-backups/face.fpk', '#Win/notes.txt', 'photo.png'):
            path = out / pid / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pid.encode())
        if mini:
            (out / 'minifaces').mkdir(exist_ok=True)
            (out / f'minifaces/player_{pid}.dds').write_bytes(b'mini')
        if picture:
            Image.new('RGB', (2048, 512), 'red').save(out / f'{pid}_vorschau.png')
        return {'id': pid, 'name': name, 'out': str(out), 'photo': 'photo.png'}

    def create(self, **options):
        target = self.root / 'pack.zip'
        made = facepack.create(self.rows, target, 'FSV Zwickau: 26/27', 'Robin', '1.0', '0.111.0',
                               {'12': 'FSV Zwickau', '7': 'FSV Zwickau'}.get, **options)
        return target, made

    def test_only_game_files_and_the_papers(self):
        target, made = self.create()
        top = 'FSV Zwickau 26 27'
        faces = f'{top}/Asset/model/character/face/real'
        files = ('#Win/face.fpk', '#Win/face.fpkd', 'sourceimages/#windx11/face_bsm_alp.ftex')
        with ZipFile(target) as archive:
            self.assertEqual(set(archive.namelist()), {
                *(f'{faces}/{pid}/{file}' for pid in ('7', '12') for file in files),
                f'{top}/Minifaces/common/render/symbol/player/12.dds',
                'LIESMICH.txt', 'README.txt', 'players.csv', 'preview.png'})
            for name in ('LIESMICH.txt', 'README.txt'):
                text = archive.read(name).decode('utf-8-sig')
                self.assertIn(f'cpk.root = ".\\livecpk\\{top}"\r\ncpk.root = ".\\livecpk\\{top}\\Minifaces"', text)
                self.assertIn('Robin', text)
                self.assertNotRegex(text, r'[{}]')
                self.assertNotIn(str(self.root), text)
            players = squad_list.parse(archive.read('players.csv').decode('utf-8-sig'))
        self.assertEqual([(p['id'], p['name'], p['team']) for p in players],
                         [('7', 'Al Roe', 'FSV Zwickau'), ('12', 'Jörg Müller', 'FSV Zwickau')])
        self.assertEqual((made['faces'], made['minifaces']), (2, 1))
        self.assertTrue(Path(made['preview']).is_file())
        self.assertEqual(import_pack(target, self.root / 'again')[1], 2)       # the program reads its own pack

    def test_an_old_pack_survives_a_failure(self):
        target = self.root / 'pack.zip'
        target.write_bytes(b'old')

        def fail(*_):
            raise OSError('disk full')
        with self.assertRaises(OSError):
            self.create(progress=fail)
        self.assertEqual(target.read_bytes(), b'old')
        self.assertEqual([p.name for p in self.root.glob('*.zip')], ['pack.zip'])
        (self.root / 'out/7/#Win/face.fpk').unlink()
        with self.assertRaises(FileNotFoundError):
            self.create()

    def test_folder_names(self):
        for name, folder in (('a/b:c*', 'a b c'), ('..', 'Facepack'), ('', 'Facepack'), ('CON', 'CON_'),
                             ('Mein "Pack" ', 'Mein Pack'), ('x' * 99, 'x' * 60)):
            self.assertEqual(facepack.folder_name(name), folder)

    def test_picture_has_a_limit_and_needs_a_preview(self):
        self.assertIsNone(facepack.overview(self.rows[1:], 'x'))
        with mock.patch.object(facepack, 'MOST', 3):
            sheet = facepack.overview([self.rows[0]] * 9, 'Ein sehr langer Titel ' * 9, 'y')
        self.assertLess(sheet.height, 400)


class AdoptTest(unittest.TestCase):
    def test_teams_of_the_list(self):
        existing = {'1': {'id': '5', 'name': 'FSV'}, '2': {'id': '', 'name': 'Old'}, '9': {'id': '', 'name': 'Stays'}}
        players = squad_list.parse('id;name;team\n1;a;fsv\n2;b;FSV\n3;c;New\n3;c;Nation\n;d;New\n4;e;\n')
        teams, new, changed = squad_list.adopt_teams(existing, players)
        self.assertEqual((new, changed), (['3'], ['2']))
        self.assertEqual(teams, {'1': existing['1'], '9': existing['9'], '2': {'id': '5', 'name': 'FSV'},
                                 '3': {'id': '', 'name': 'New'}})
        self.assertEqual(existing['2']['name'], 'Old')
        self.assertEqual(squad_list.adopt_teams(teams, players)[1:], ([], []))


if __name__ == '__main__':
    unittest.main()
