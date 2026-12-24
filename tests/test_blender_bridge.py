import tempfile
import unittest
from pathlib import Path

from faceforge import blender_bridge as bb


class Bridge(unittest.TestCase):
    def test_command_passes_the_work_folder_to_the_script(self):
        cmd = bb.command('blender.exe', Path('w'))
        self.assertEqual(cmd[-2:], ['--', 'w'])
        self.assertTrue(cmd[2].endswith(bb.SCRIPT))

    def test_the_script_compiles(self):
        compile(bb.BLENDER_SCRIPT, 'blender', 'exec')

    def test_seam_partner_follows(self):
        import numpy as np
        old = [np.array([[0.0, 0, 0], [1, 0, 0]]), np.array([[0.0, 0, 0]])]
        new = [np.array([[0.0, 0.5, 0], [1, 0, 0]]), old[1].copy()]
        self.assertEqual(bb.weld(old, new).tolist(), [[0, 0.5, 0], [1, 0, 0], [0, 0.5, 0]])

    def test_compare_levels(self):
        state = {'faces': 'a', 'uv': 'u', 'materials': ['m'], 'modifiers': [], 'shapekeys': 0}
        names, points, counts = ['x', 'y'], {'x': [0, 0], 'y': [0]}, {'x': 2, 'y': 1}
        base = {'x': state, 'y': state}
        self.assertEqual(bb.compare(names, base, base, points, counts), [])
        now = {'x': dict(state, faces='b', uv='v')}
        self.assertEqual(bb.compare(names, base, now, points, counts, ['Cube']),
                         [('missing', ['y']), ('topology', ['x']), ('uv', ['x']), ('extra', ['Cube'])])
        self.assertEqual(bb.compare(['x'], base, base, {'x': [0]}, counts), [('count', ['x'])])
        warning = bb.Check(None, '', None, [('uv', ['x'])], 1, [])
        self.assertFalse(warning.blocked)
        self.assertTrue(bb.Check(None, '', None, [('topology', ['x'])], 0, []).blocked)

    def test_missing_result_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(bb.changed_at(tmp))
            with self.assertRaises(bb.BridgeError) as caught:
                bb.inspect(tmp)
            self.assertEqual(caught.exception.args[0], 'unreadable')


if __name__ == '__main__':
    unittest.main()
