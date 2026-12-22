import os
import tempfile
import unittest

import numpy as np

from faceforge import shape_model as sm


class ShapeModelTests(unittest.TestCase):
    def make(self):
        rng = np.random.default_rng(0)
        base = rng.normal(size=(50, 3))
        mode = rng.normal(size=(50, 3))
        X = np.stack([base + c * mode for c in rng.normal(size=60)])
        path = os.path.join(tempfile.mkdtemp(), 'm.npz')
        return base, mode, sm.build(X, rng.random((50, 2)), components=5, path=path)

    def test_fit_recovers_known_direction(self):
        base, mode, model = self.make()
        target = base + 1.5 * mode
        ids = np.arange(0, 50, 2)
        dc = model.fit_delta(model.mean.reshape(-1, 3), ids, target[ids], prior=0.0)
        got = model.shape(model.project(model.mean.reshape(-1, 3)) + dc)
        self.assertLess(np.abs(got - target).max(), 0.05)

    def test_prior_holds_back_rare_directions(self):
        base, mode, model = self.make()
        ids = np.arange(50)
        rare = model.basis[-1].reshape(-1, 3)                  # direction in which real heads differ least
        t = model.mean.reshape(-1, 3) + 0.5 * rare
        free = np.linalg.norm(model.fit_delta(model.mean.reshape(-1, 3), ids, t, prior=0.0))
        held = np.linalg.norm(model.fit_delta(model.mean.reshape(-1, 3), ids, t, prior=50.0))
        self.assertLess(held, free)


if __name__ == '__main__':
    unittest.main()
