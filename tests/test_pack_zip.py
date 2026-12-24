import tempfile
import unittest
import zipfile
from pathlib import Path

from faceforge.pack_zip import PackZipError, import_pack


class PackZip(unittest.TestCase):
    def zipped(self, folder, names):
        path = folder / 'My Pack.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            for name in names:
                archive.writestr(name, b'x')
        return path

    def test_only_face_files_land_in_a_new_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = self.zipped(tmp, ['a/real/12/#Win/face.fpk', 'a/real/12/sourceimages/#windx11/face_bsm_alp.ftex',
                                       'a/real/12/setup.exe', 'readme.txt'])
            first, count = import_pack(source, tmp / 'out')
            second, _ = import_pack(source, tmp / 'out')
            self.assertEqual((count, first.name, second.name), (1, 'My Pack', 'My Pack_2'))
            self.assertTrue((first / '12/#Win/face.fpk').is_file())
            self.assertFalse(list(first.rglob('*.exe')) + list(first.rglob('*.txt')))

    def test_refuses_entries_that_leave_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for bad in ('../12/#Win/face.fpk', '/12/#Win/face.fpk', 'C:/12/#Win/face.fpk'):
                with self.assertRaises(PackZipError) as caught:
                    import_pack(self.zipped(tmp, [bad]), tmp / 'out')
                self.assertEqual(caught.exception.args[0], 'unsafe')
            self.assertFalse((tmp / '12').exists())

    def test_zip_without_faces_or_damaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with self.assertRaises(PackZipError) as caught:
                import_pack(self.zipped(tmp, ['readme.txt']), tmp / 'out')
            self.assertEqual(caught.exception.args[0], 'empty')
            (tmp / 'broken.zip').write_bytes(b'no zip')
            with self.assertRaises(PackZipError) as caught:
                import_pack(tmp / 'broken.zip', tmp / 'out')
            self.assertEqual(caught.exception.args[0], 'unreadable')


if __name__ == '__main__':
    unittest.main()
