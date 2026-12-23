import tempfile
import unittest
from pathlib import Path

from faceforge import game_center as gc


def make_face(out, pid, payload=b'new'):
    folder = Path(out) / pid / '#Win'
    folder.mkdir(parents=True)
    (folder / 'face.fpk').write_bytes(payload)
    return {'id': pid, 'out': str(out)}


class GameCenterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / 'out'
        self.mod = self.root / 'Game' / 'SiderAddons' / 'livecpk' / 'FaceForge'
        self.mod.mkdir(parents=True)

    def test_find_livecpk_and_mods(self):
        found = gc.find_livecpk([self.root])
        self.assertEqual(found, [self.mod.parent])
        self.assertEqual(gc.mod_folders(found[0]), [self.mod])

    def test_install_and_undo_new_face(self):
        row = make_face(self.out, '100')
        mini = self.out / 'minifaces'
        mini.mkdir()
        (mini / 'player_100.dds').write_bytes(b'dds')
        journal = gc.install([row], self.mod)
        self.assertEqual((self.mod / gc.FACE_PATH / '100/#Win/face.fpk').read_bytes(), b'new')
        self.assertEqual((self.mod / gc.MINI_PATH / '100.dds').read_bytes(), b'dds')
        gc.undo(journal)
        self.assertFalse((self.mod / gc.FACE_PATH / '100').exists())
        self.assertFalse((self.mod / gc.MINI_PATH / '100.dds').exists())
        gc.undo(journal)  # safe twice

    def test_replace_is_restored(self):
        old = self.mod / gc.FACE_PATH / '100/#Win'
        old.mkdir(parents=True)
        (old / 'face.fpk').write_bytes(b'old')
        journal = gc.install([make_face(self.out, '100')], self.mod)
        self.assertEqual((old / 'face.fpk').read_bytes(), b'new')
        gc.undo(journal)
        self.assertEqual((old / 'face.fpk').read_bytes(), b'old')

    def test_failure_rolls_everything_back(self):
        old = self.mod / gc.FACE_PATH / '100/#Win'
        old.mkdir(parents=True)
        (old / 'face.fpk').write_bytes(b'old')
        good = make_face(self.out, '100')
        bad = {'id': '200', 'out': str(self.out)}  # no face.fpk
        with self.assertRaises(FileNotFoundError):
            gc.install([good, bad], self.mod)
        self.assertEqual((old / 'face.fpk').read_bytes(), b'old')
        self.assertFalse((self.mod / gc.FACE_PATH / '200').exists())
        self.assertEqual(gc.installs(self.mod), [])

    def test_sider_folder_and_missing_mod_resolve_to_the_faceforge_mod(self):
        sider = self.mod.parent.parent
        self.assertEqual(gc.default_mod(sider), '')                     # no sider.ini yet
        self.assertIsNone(gc.sider_of(self.mod))
        (sider / 'sider.ini').write_bytes(b'[sider]\r\n')
        self.mod.rmdir()
        self.assertEqual(gc.resolve_mod(str(sider)), self.mod)
        self.assertEqual(gc.resolve_mod(gc.default_mod(sider)), self.mod)
        self.assertEqual(gc.sider_of(self.mod), sider)
        self.assertIsNone(gc.resolve_mod(''))
        self.assertIsNone(gc.resolve_mod(str(self.root / 'nowhere')))

    def test_sider_ini_gets_the_root_once_and_keeps_its_bytes(self):
        sider = self.mod.parent.parent
        ini = sider / 'sider.ini'
        before = b'; K\xf6pfe\r\n[sider]\r\ncpk.root = ".\\livecpk\\Other"\r\n'
        ini.write_bytes(before)
        self.assertTrue(gc.missing_root(sider, self.mod))
        backup = gc.add_root(sider, self.mod)
        self.assertEqual(backup.read_bytes(), before)
        self.assertEqual(ini.read_bytes(), before.replace(
            b'cpk.root', b'cpk.root = ".\\livecpk\\FaceForge"\r\ncpk.root', 1))
        self.assertFalse(gc.missing_root(sider, self.mod))

    def test_only_built_faces_count(self):
        self.assertTrue(gc.is_built(make_face(self.out, '100')))
        self.assertFalse(gc.is_built({'id': '200', 'out': str(self.out)}))

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            gc.plan([{'id': '../x', 'out': str(self.out)}], self.mod)


if __name__ == '__main__':
    unittest.main()
