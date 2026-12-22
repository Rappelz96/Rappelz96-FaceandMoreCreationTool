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

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            gc.plan([{'id': '../x', 'out': str(self.out)}], self.mod)


if __name__ == '__main__':
    unittest.main()
