import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from faceforge import head_match as hm


def face(width=1.0, jaw=0.8):
    """Frontal test points: y up."""
    p = np.zeros((478, 3))
    for i, xy in {10: (0, 1.3), 152: (0, 0), 234: (-.5, .7), 454: (.5, .7), 54: (-.4, 1.1), 284: (.4, 1.1),
                  116: (-.45, .7), 345: (.45, .7), 172: (-jaw / 2, .3), 397: (jaw / 2, .3), 150: (-.25, .12),
                  379: (.25, .12), 148: (-.1, .02), 377: (.1, .02), 33: (-.3, .8), 133: (-.12, .8),
                  362: (.12, .8), 263: (.3, .8), 98: (-.12, .5), 327: (.12, .5), 2: (0, .48), 61: (-.2, .3),
                  291: (.2, .3), 0: (0, .36), 17: (0, .2)}.items():
        p[i, :2] = xy[0] * width, xy[1]
        p[i, 2] = 0.3 * np.cos(xy[0] * 3)
    return p


class HeadMatchTests(unittest.TestCase):
    def test_features_do_not_depend_on_size_or_position(self):
        np.testing.assert_allclose(hm.features(face()), hm.features(face() * 3 + 5))

    def test_turned_photo_points_are_brought_to_the_front(self):
        a = np.radians(25)
        turn = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        photo = face() @ turn.T
        photo[:, 1:] *= -1                                   # image coordinates
        np.testing.assert_allclose(hm.features(hm.frontal(photo, face())), hm.features(face()), atol=0.02)

    def test_the_similar_shape_is_closest(self):
        population = {'round': hm.features(face(width=1.2)), 'narrow': hm.features(face(width=0.85)),
                      'wide_jaw': hm.features(face(jaw=0.95)), 'broken': None}
        d = hm.distances(hm.features(face(jaw=0.93)), population)
        self.assertEqual(min(d, key=d.get), 'wide_jaw')
        self.assertNotIn('broken', d)

    def test_cache_measures_each_head_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs = []
            for name in ('a', 'b'):
                d = Path(tmp, name, '#Win')
                d.mkdir(parents=True)
                (d / 'face.fpk').write_bytes(b'x')
                dirs.append(str(d.parent))
            values = [hm.features(face()), ValueError('broken')]
            path = str(Path(tmp, 'geo.npz'))
            with mock.patch.object(hm, 'head_features', side_effect=values) as measure:
                first = hm.build(dirs, None, path=path)
                second = hm.build(dirs, None, path=path)
            self.assertEqual(measure.call_count, 2)
            np.testing.assert_allclose(second[dirs[0]], first[dirs[0]])
            self.assertIsNone(second[dirs[1]])


if __name__ == '__main__':
    unittest.main()
