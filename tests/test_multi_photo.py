"""Several front photos of one player: the shape gets closer, bad photos stay out, one photo changes nothing."""
import unittest
from unittest import mock

import numpy as np

from faceforge import landmarks, multi_photo as mp, photo_points, reshape
from tools import photo2face


def face(rng=None, yaw=0.0, pitch=0.0, size=300.0, noise=0.0, shift=(200.0, 200.0), warp=0.0):
    """478 landmarks on the front of an ellipsoid head, seen from the front (x right, y down, z small = near)."""
    base = np.random.default_rng(7)
    x, y = base.uniform(-0.9, 0.9, 478), base.uniform(-0.9, 0.9, 478)
    for index, place in {10: (0, -0.95), 152: (0, 0.95), 234: (-0.93, 0), 454: (0.93, 0), 61: (-0.25, 0.45),
                         291: (0.25, 0.45), 13: (0, 0.45), 14: (0, 0.452)}.items():
        x[index], y[index] = place
    points = np.stack([0.38 * x, 0.5 * y, -0.4 * np.sqrt(np.clip(1.9 - x * x - y * y, 0, None))], 1)
    points[:, 0] *= 1 + warp * points[:, 1]
    a, b = np.radians(yaw), np.radians(pitch)
    points = points @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    points = points @ np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    points = points * size + [*shift, 0]
    return points + (rng.normal(0, noise * size, points.shape) if noise else 0)


class FuseTest(unittest.TestCase):
    def error(self, L):
        ids = np.setdiff1d(np.arange(468), landmarks.IRIS)
        true = face()
        return np.linalg.norm((mp.align(L, true, np.arange(468)) - true)[ids, :2], axis=1).mean() / mp.height(true)

    def test_more_photos_are_closer(self):
        errors = {1: [], 3: [], 6: []}
        for seed in range(6):
            rng = np.random.default_rng(seed)
            shots = [face(rng, rng.uniform(-9, 9), rng.uniform(-6, 6), rng.uniform(150, 500), 0.012) for _ in range(6)]
            for count in errors:
                errors[count].append(self.error(mp.fuse(shots[0], shots[1:count])[0]))
        one, three, six = (np.mean(errors[count]) for count in (1, 3, 6))
        self.assertLess(three, 0.8 * one)
        self.assertLess(six, three)

    def test_the_straightest_photo_is_the_frame_unless_points_were_set_by_hand(self):
        main, other = face(yaw=12), face(yaw=1, shift=(900, 50))
        fused, frame, reasons = mp.fuse(main, [other])
        self.assertEqual((frame, reasons), (1, [None]))
        self.assertGreater(fused[:, 0].min(), 600)                                  # lies over the other photo
        fused, frame, _ = mp.fuse(main, [other], corrected=True)
        self.assertEqual(frame, 0)
        np.testing.assert_array_equal(fused[landmarks.LEFT_EYE], main[landmarks.LEFT_EYE])

    def test_unusable_photos_stay_out(self):
        rng = np.random.default_rng(0)
        main = face()
        fused, frame, reasons = mp.fuse(main, [None, face(size=60), face(yaw=30), face(rng, noise=0.2)])
        self.assertEqual(reasons, ['no_face', 'small', 'turned', 'different'])
        self.assertIs(fused, main)
        self.assertEqual(frame, 0)
        self.assertEqual(mp.fuse(main, [face()] * 10)[2], [None] * mp.MOST + ['many'] * 2)

    def test_one_bad_point_does_not_pull_the_others(self):
        main, bad = face(), face()
        bad[50, :2] += 80
        fused = mp.fuse(main, [face(), bad, face()])[0]
        self.assertLess(np.linalg.norm(fused[50, :2] - main[50, :2]), 6)


class ViewTest(unittest.TestCase):
    def view(self, extra, active=None):
        pictures = {1: face(yaw=10), 2: face(yaw=0), 3: None}
        photo = np.full((400, 300, 3), 1, np.uint8)
        debug = {}
        with mock.patch.object(landmarks, 'detect', side_effect=lambda rgb: pictures[int(rgb[0, 0, 0])]), \
                mock.patch.object(landmarks, '_run', side_effect=lambda _get, rgb: pictures[int(rgb[0, 0, 0])]), \
                mock.patch.object(photo_points, '_active', active):
            return mp.shape_view(photo, [np.full((9, 9, 3), n, np.uint8) for n in extra], debug), debug

    def test_picture_and_its_own_points_belong_together(self):
        (photo, own, _shape), debug = self.view([3, 2])
        self.assertEqual(photo[0, 0, 0], 2)
        np.testing.assert_array_equal(own, face(yaw=0))
        self.assertEqual((debug['front_photos'], debug['front_left_out']), (2, ['no_face', None]))
        (photo, _own, _shape), _ = self.view([2], active=((300, 400), None, None))
        self.assertEqual(photo[0, 0, 0], 1)

    def test_nothing_usable_means_the_old_way(self):
        self.assertIsNone(self.view([3])[0])
        self.assertIsNone(self.view([])[0])

    def test_one_photo_never_reaches_the_new_code(self):
        head = mock.MagicMock(parts=[mock.Mock(material='fox_skin_mat', pos=np.zeros((3, 3)))])
        with mock.patch.object(mp, 'shape_view') as view, mock.patch.object(reshape, 'shape_field') as field, \
                mock.patch.object(reshape, 'apply_field'), mock.patch.object(reshape, 'calm_eyes'):
            reshape.reshape_to_photo(head, np.zeros((4, 4, 3), np.uint8), passes=1)
        view.assert_not_called()
        self.assertNotIn('view', field.call_args.kwargs)


class KeyTest(unittest.TestCase):
    def test_extra_photos_are_part_of_the_fit_cache_key(self):
        image = np.zeros((4, 4, 3), np.uint8)
        keys = [photo2face.fit_key('none', image, [], fronts=fronts)
                for fronts in ((), [('a', image)], [('a', image + 1)])]
        self.assertEqual(len(set(keys)), 3)
        self.assertEqual(keys[0], photo2face.fit_key('none', image, []))


class NameTest(unittest.TestCase):
    def test_numbered_files(self):
        photos = ['x/Max Müller.jpg', 'x/Jo Doe 1.png', 'x/Doe.jpg']
        for name, hit in (('Max Müller 2.jpg', 0), ('max_müller(3).png', 0), ('MAX-MÜLLER-02.webp', 0),
                          ('Jo Doe 2.jpg', 1), ('Max Müller.png', None), ('Doe 2.jpg', None),
                          ('Max Müller 123456.jpg', None), ('Max Müller 45.jpg', None), ('Al Roe 2.jpg', None),
                          ('12 2.jpg', None), ('Max Müller 2022.jpg', None)):
            self.assertEqual(mp.same_player(name, photos), hit, name)
        self.assertIsNone(mp.same_player('Max Müller 2.jpg', ['a/Max Müller.jpg', 'b/max müller.png']))


if __name__ == '__main__':
    unittest.main()
