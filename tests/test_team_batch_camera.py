import json
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from faceforge import batch_report
from faceforge import camera_panel as cp
from faceforge import team_batch as tb
from faceforge import view_polish
from faceforge import viewport_photo as vp
from faceforge.camera_panel import light_angles, light_vector
from faceforge.model_viewer import Camera
from faceforge.photocheck import describe
from faceforge.update_installer import KNOWN_PROGRAM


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
        self.assertEqual(found, {('a.jpg', ''), ('b.png', 'Bayern'), ('c.jpg', 'Bayern/deeper'), ('d.JPG', 'Dortmund')})

    def test_ids_in_team_folders_are_taken(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, '900000'))
            os.makedirs(os.path.join(d, 'Bayern', '900001'))
            self.assertEqual(tb.used_ids(d), {'900000', '900001'})

    def test_states_and_team_folders(self):
        from faceforge import team_folders
        self.addCleanup(setattr, tb, 'out_folder', tb.out_folder)
        team_folders.keep_old_folders(tb)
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


class ViewportPhotoTests(unittest.TestCase):
    def test_alignment_survives_zoom_and_shift(self):
        camera = Camera(zoom=1.6, pan_x=0.1, pan_y=-0.05)
        points = np.array([100 + 120j, 180 + 118j, 140 + 230j])
        head = vp.to_head(points, 400, camera)
        np.testing.assert_allclose(vp.to_screen(head, 400, camera), points)
        photo = points * 2 + (30 - 10j)
        a, b = vp.similarity(photo, points)
        np.testing.assert_allclose(a * photo + b, points)

    def test_front_view_only(self):
        self.assertTrue(vp.front(Camera()))
        self.assertTrue(vp.front(Camera(yaw=360)))
        self.assertFalse(vp.front(Camera(yaw=40)))

    def test_switched_off_leaves_the_picture(self):
        image = Image.new('RGB', (64, 64))
        self.assertIs(vp.ViewportPhoto().compose(image, 'nowhere', Camera()), image)

    def test_transparent_parts_of_a_photo_stay_invisible(self):
        photo = Image.new('RGB', (64, 64), (200, 100, 50))
        points = np.array([20 + 24j, 44 + 24j, 32 + 50j])
        head = vp.to_head(points, 64, Camera())
        result = vp.overlay(Image.new('RGB', (64, 64)), photo, points, head, Camera(), 0.5, Image.new('L', (64, 64)))
        self.assertEqual(result.getpixel((32, 32)), (0, 0, 0))

    def test_light_direction_round_trip(self):
        for side, height in ((0, 0), (80, 29), (-120, -45)):
            self.assertEqual(light_angles(light_vector(side, height)), {'side': side, 'height': height})


class BatchReportTests(unittest.TestCase):
    def test_outcomes_reasons_and_file(self):
        rows = {'a': {'id': '1', 'name': 'A', 'team': 'X', 'status_key': 'done', 'source_photo': 'a.png'},
                'b': {'id': '2', 'name': 'B', 'team': 'X', 'status_key': 'failed', 'error': 'disk full'},
                'c': {'id': '', 'name': 'C', 'team': ''}}
        plan = [('a', rows['a'], 'ready', True, 'out'), ('b', rows['b'], 'ready', True, 'out'),
                ('c', rows['c'], 'unclear', False, 'out')]
        found = batch_report.entries(plan, rows, lambda key, **_: key, 'en')
        self.assertEqual([e['outcome'] for e in found], ['failed', 'unclear', 'built'])
        self.assertEqual(found[0]['notes'], ['disk full'])
        with tempfile.TemporaryDirectory() as out:
            with open(batch_report.save(out, found), encoding='utf-8') as stream:
                text = stream.read()
        self.assertIn('disk full', text)
        self.assertNotIn('()', text)


class SidePhotoTests(unittest.TestCase):
    def test_stored_next_to_the_face_and_removed(self):
        with tempfile.TemporaryDirectory() as out:
            face = os.path.join(out, '123')
            entry = dict(path='p.png', yaw=90.0, pitch=0.0, size=70.0, x=8.0, y=0.0, tilt=5.0)
            self.assertTrue(vp.ViewportPhoto().set_side(face, entry))
            photo = vp.ViewportPhoto()
            self.assertEqual(photo.side(face), entry)
            self.assertTrue(photo.side_matches(face, Camera(yaw=90)))
            self.assertFalse(photo.side_matches(face, Camera(yaw=40)))
            photo.set_side(face, None)
            self.assertIsNone(vp.read_side(face))

    def test_broken_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as out:
            with open(os.path.join(out, '5_view.json'), 'w', encoding='utf-8') as stream:
                json.dump({'path': 'x'}, stream)
            self.assertIsNone(vp.read_side(os.path.join(out, '5')))

    def test_centre_of_the_photo_lands_on_its_place(self):
        camera = Camera(yaw=90, zoom=1.5, pan_x=0.1)
        entry = dict(size=50, x=10, y=-5, tilt=20)
        a, b = vp.side_transform(entry, (200, 300), 400, camera)
        np.testing.assert_allclose(a * (100 + 150j) + b, vp.to_screen(0.1 - 0.05j, 400, camera))
        self.assertAlmostEqual(abs(a) * 300, 0.5 * 400 * 1.5)


class CanvasFocusTests(unittest.TestCase):
    def test_every_mouse_button_gives_the_view_the_keyboard(self):
        bound = {}

        class Canvas:
            def bind(self, sequence, function, add=None):
                bound[sequence] = add

        cp.bind_keys(type('W', (), {'canvas': Canvas()})())
        for button in (1, 2, 3):              # added to the view's own handler of that button
            self.assertEqual(bound[f'<ButtonPress-{button}>'], '+')


class LeagueFolderTests(unittest.TestCase):
    def test_league_and_team(self):
        with tempfile.TemporaryDirectory() as root:
            touch(os.path.join(root, 'Liga', 'Team', '1.png'))
            touch(os.path.join(root, 'Liga', '2.png'))
            found = {os.path.basename(path): team for path, team in tb.scan(root, ('.png',))}
            self.assertEqual(found, {'1.png': 'Liga/Team', '2.png': 'Liga'})
            os.makedirs(os.path.join(root, 'out', 'Liga', 'Team', '77'))
            self.assertIn('77', tb.used_ids(os.path.join(root, 'out')))
        self.assertEqual(tb.out_folder('o', 'Liga/Team', {}), os.path.join('o', 'Liga', 'Team'))
        self.assertEqual(tb.entry_for('Liga/Team', {})['name'], 'Team')
        self.assertEqual(tb.out_folder('o', '../Team', {}), os.path.join('o', 'Team'))


class PolishTests(unittest.TestCase):
    def test_photo_check_reasons_follow_the_language(self):
        reasons = [('small_face', {'f': 160, 'g': 200})]
        self.assertIn('160', describe(reasons, 'fr'))
        self.assertNotEqual(describe(reasons, 'fr'), describe(reasons, 'en'))

    def test_chosen_photo_survives_removing_the_side_photo(self):
        with tempfile.TemporaryDirectory() as out:
            face, picture = os.path.join(out, '9'), os.path.join(out, 'p.png')
            touch(picture)
            photo = view_polish.Photo()
            photo.set_photo(face, picture)
            photo.set_side(face, dict(path=picture, yaw=90.0, pitch=0.0, size=70.0, x=0.0, y=0.0, tilt=0.0))
            photo.set_side(face, None)
            self.assertEqual(view_polish.Photo().chosen_photo(face), picture)


class UpdaterKnowsEveryFileTests(unittest.TestCase):
    def test_no_program_file_is_missing(self):
        """A file the updater does not know cannot be changed by a later update of a fresh install."""
        root = Path(__file__).resolve().parents[1]
        known = {name.casefold() for name in KNOWN_PROGRAM}
        missing = [p.relative_to(root).as_posix() for folder in ('faceforge', 'tools')
                   for p in (root / folder).glob('*.py') if p.relative_to(root).as_posix().casefold() not in known]
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
