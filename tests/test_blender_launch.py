import os
import tempfile
import unittest

from faceforge import blender_launch as bl


class BlenderLaunchTests(unittest.TestCase):
    def make(self, root, *versions):
        paths = []
        for v in versions:
            d = os.path.join(root, 'Blender Foundation', 'Blender ' + v)
            os.makedirs(d)
            p = os.path.join(d, 'blender.exe')
            open(p, 'w').close()
            paths.append(p)
        return paths

    def test_newest_version_wins_numerically(self):
        root = tempfile.mkdtemp()
        paths = self.make(root, '2.93', '4.2', '3.6')
        pattern = os.path.join(root, 'Blender Foundation', 'Blender *', 'blender.exe')
        self.assertEqual(bl.find_blender('', (pattern,)), paths[1])
        self.assertEqual(bl.find_blender('', (os.path.join(root, 'none', '*.exe'),)), '')

    def test_saved_path_first_and_launch(self):
        root = tempfile.mkdtemp()
        exe = self.make(root, '4.2')[0]
        calls = []
        self.assertEqual(bl.find_blender(exe, ()), exe)
        bl.launch(exe, popen=lambda cmd, **kw: calls.append((cmd, kw)))
        self.assertEqual(calls[0][0], [exe])
        with self.assertRaises(FileNotFoundError):
            bl.launch(os.path.join(root, 'missing.exe'), popen=lambda *a, **k: None)


if __name__ == '__main__':
    unittest.main()
