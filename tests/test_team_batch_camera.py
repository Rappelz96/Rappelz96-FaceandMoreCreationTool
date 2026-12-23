import os
import tempfile
import unittest
from pathlib import Path

from faceforge import camera_panel as cp
from faceforge import team_batch as tb
from faceforge.model_viewer import Camera


def touch(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'x')


class TeamBatchTest(unittest.TestCase):
    def test_sub_folders_are_teams(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ('a.jpg', 'Bayern/b.png', 'Bayern/deeper/c.jpg', 'Dortmund/d.JPG', 'notes.txt', '.x/e.jpg'):
                touch(os.path.join(d, name))
            found = {(os.path.basename(p), team) for p, team in tb.scan(d, ('.jpg', '.png'))}
        self.assertEqual(found, {('a.jpg', ''), ('b.png', 'Bayern'), ('d.JPG', 'Dortmund')})

    def test_ids_in_team_folders_are_taken(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, '900000'))
            os.makedirs(os.path.join(d, 'Bayern', '900001'))
            self.assertEqual(tb.used_ids(d), {'900000', '900001'})

    def test_states_and_team_folders(self):
        stored = {'1': {'id': '12', 'name': 'Bayern'}}
        with tempfile.TemporaryDirectory() as d:
            touch(os.path.join(d, '12_Bayern', '7', '#Win', 'face.fpk'))
            rows = [('a', {'id': '5', 'team': 'bayern'}), ('b', {'id': '5', 'team': 'bayern'}),
                    ('c', {'id': '7', 'team': 'Bayern'}), ('d', {'id': '', 'team': '', 'match': {'status': 'ambiguous'}}),
                    ('e', {'id': '', 'team': ''}), ('f', {'id': '9', 'team': '', 'match': {'status': 'unsure'}}),
                    ('g', {'id': '8', 'team': '', 'check': ('bad', [('no_face', {})])})]
            plan = tb.plan(rows, d, stored)
            self.assertEqual([line[2] for line in plan],
                             ['ready', 'twice', 'built', 'unclear', 'new', 'unclear', 'noface'])
            self.assertEqual([line[3] for line in plan], [True, False, False, False, True, False, False])
            self.assertEqual(plan[2][4], os.path.join(d, '12_Bayern'))
            self.assertEqual(plan[4][4], d)
            self.assertTrue(tb.plan(rows, d, stored, rebuild=True)[2][3])

    def test_unsafe_team_name_stays_inside_output(self):
        folder = tb.out_folder('out', '../..\\evil', {})
        self.assertEqual(os.path.dirname(folder), 'out')
        self.assertNotIn('..', os.path.basename(folder)[:2])


class CameraTest(unittest.TestCase):
    def test_keys(self):
        cam = Camera()
        self.assertEqual(cp.pressed(cam, ('yaw', -5, 5), 'Left').yaw, 355)
        self.assertEqual(cp.pressed(Camera(pitch=90), ('pitch', -5, 5), 'Down').pitch, 90)
        self.assertLess(cp.pressed(cam, ('pan',), 'Left').pan_x, 0)
        self.assertEqual(cp.pressed(Camera(zoom=8), ('zoom',), 'plus').zoom, 8)

    def test_slider_values_match_camera(self):
        for field, _key, low, high, factor in cp.SLIDERS:
            for value in (low, high, 0 if low < 0 else 100):
                camera = cp.moved(Camera(), field, value)
                expected = -180 if field == 'yaw' and value == 180 else value
                self.assertEqual(cp.shown(camera, field, factor), expected, (field, value))

    def test_every_key_is_listed_once(self):
        symbols = [s for _l, _t, group, _a in cp.KEYS for s in group]
        self.assertEqual(len(symbols), len(set(symbols)))


if __name__ == '__main__':
    unittest.main()
