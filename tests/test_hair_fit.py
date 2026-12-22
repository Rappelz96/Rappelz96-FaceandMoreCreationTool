import unittest

import numpy as np

from faceforge import hair_transform as ht


def _sphere(n=400, radius=1.0, seed=3):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True) * radius


class AutoFitTests(unittest.TestCase):
    def _target(self, shift):
        skin = _sphere(3000) * 0.1
        hair = skin[::6] * 1.0 + np.array(shift)
        hair = hair[(hair[:, 1] > -0.05)]                      # a cap, not a closed ball
        vertices = {'position': np.c_[hair, np.ones(len(hair))].astype(np.float32)}
        index = np.arange(len(hair))
        weights = np.ones(len(hair))
        return [(vertices, index, weights, skin)], ht.pivot_of(vertices['position'][:, :3], index)

    def test_a_group_floating_off_the_head_is_moved_back(self):
        targets, pivot = self._target((0.0, 0.004, 0.0))
        adjust, info = ht.auto_adjust(targets, pivot)
        self.assertLess(info['after'], info['before'])
        self.assertLess(adjust.dy, -0.002)                      # moved down towards the head
        self.assertTrue(all(lo <= getattr(adjust, k) <= hi for k, (lo, hi) in ht.LIMITS.items()))

    def test_a_group_that_already_fits_stays_as_it_is(self):
        targets, pivot = self._target((0.0, 0.0, 0.0))
        adjust, info = ht.auto_adjust(targets, pivot)
        self.assertLessEqual(info['after'], info['before'])
        self.assertLess(abs(adjust.dx) + abs(adjust.dy) + abs(adjust.dz), 0.0015)

    def test_same_input_same_result_and_no_skin_means_no_change(self):
        targets, pivot = self._target((0.003, 0.0, 0.0))
        self.assertEqual(ht.auto_adjust(targets, pivot)[0], ht.auto_adjust(targets, pivot)[0])
        vertices, index, weights, _skin = targets[0]
        adjust, info = ht.auto_adjust([(vertices, index, weights, None)], pivot)
        self.assertTrue(adjust.identity)


if __name__ == '__main__':
    unittest.main()
