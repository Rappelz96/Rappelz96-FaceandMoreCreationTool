"""Building the hairstyle index: nothing measured twice after a stop, and no helper process left behind."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from faceforge import hairmatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class HairIndexBuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.faces = os.path.join(temp.name, 'real')
        self.index = os.path.join(temp.name, 'hair_index.json')
        for number in range(5):
            os.makedirs(os.path.join(self.faces, str(number), '#Win'))
            open(os.path.join(self.faces, str(number), '#Win', 'face.fpk'), 'wb').close()
        self.measured = []
        for name, value in (('SAVE_EVERY', 0), ('reference_uvs', lambda _: {}), ('donor_features', self.features)):
            patch = mock.patch.object(hairmatch, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.stop_at = None

    def features(self, folder, _ref_uv):
        number = os.path.basename(folder)
        if number == self.stop_at:
            raise KeyboardInterrupt
        self.measured.append(number)
        if number == '1':
            raise ValueError('broken')
        return {'tail': 0.0, 'off': float(number)}

    def build(self, **kwargs):
        return hairmatch.build_index([self.faces], None, index_path=self.index, **kwargs)

    def test_a_stopped_build_continues_where_it_was(self):
        self.stop_at = '3'
        with self.assertRaises(KeyboardInterrupt):
            self.build()
        with open(self.index, encoding='utf-8') as handle:
            self.assertEqual(len(json.load(handle)['heads']), 3)
        self.stop_at, self.measured = None, []
        self.assertEqual(len(self.build()['heads']), 5)
        self.assertEqual(self.measured, ['3', '4'])

    def test_a_broken_folder_is_noted_and_progress_only_goes_up(self):
        seen = []
        index = self.build(progress=lambda number, total, folder, error: seen.append((number, error)))
        self.assertIsNone(index['heads'][os.path.join(self.faces, '1')]['features'])
        self.assertEqual([error for _, error in seen if error], ['Fehler: broken'])
        self.assertEqual([number for number, _ in seen], sorted(number for number, _ in seen))


SCRIPT = '''import os, sys, time
sys.path.insert(0, sys.argv[1])
from faceforge import parallel

def work(_):
    time.sleep(0.1)
    return os.getpid()

if __name__ == '__main__':
    results = parallel.ordered(work, range(1000), 2)
    print(*{next(results) for _ in range(6)}, flush=True)
    time.sleep(120)
'''


@unittest.skipUnless(sys.platform == 'win32', 'the program runs on Windows')
class HelpersEndWithTheBuildTest(unittest.TestCase):
    def test_stopping_the_build_ends_its_helper_processes(self):
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        with tempfile.TemporaryDirectory() as folder:
            script = os.path.join(folder, 'build.py')
            with open(script, 'w', encoding='utf-8') as handle:
                handle.write(SCRIPT)
            with subprocess.Popen([sys.executable, script, ROOT], stdout=subprocess.PIPE, text=True) as build:
                helpers = [int(word) for word in build.stdout.readline().split()]
                handles = [kernel32.OpenProcess(0x100001, False, pid) for pid in helpers]   # wait and terminate
                build.kill()
        self.assertTrue(helpers)
        left = 0
        for handle in handles:
            if handle and kernel32.WaitForSingleObject(handle, 20000) != 0:
                left += 1
                kernel32.TerminateProcess(handle, 1)
            if handle:
                kernel32.CloseHandle(handle)
        self.assertEqual(left, 0)


if __name__ == '__main__':
    unittest.main()
