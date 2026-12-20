"""Hair/beard group transform: arithmetic only, no files."""
from types import SimpleNamespace
from unittest import TestCase
import numpy as np
from faceforge import hair_transform as ht


def mesh():
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [2, 1, 0], [2, 0, 0]], np.float32)
    nrm = np.tile(np.array([0, 0, 1, 1], np.float16), (6, 1))
    tri = np.array([[0, 1, 2], [1, 3, 2], [1, 5, 3], [5, 4, 3]])
    vertices = {'position': pos, 'normal': nrm, 'tangent': np.tile(np.array([1, 0, 0, 1], np.float16), (6, 1)),
                'uv0': np.zeros((6, 2), np.float16)}
    return SimpleNamespace(vertices=vertices, triangles=tri)


class TransformTests(TestCase):
    def setUp(self):
        self.mesh = mesh()
        self.mask = np.array([True, True, False, False])           # first two triangles = group
        self.index, self.weights = ht.group_vertices(self.mesh.triangles, self.mask)

    def test_border_vertices_move_half(self):
        self.assertEqual(self.index.tolist(), [0, 1, 2, 3])
        self.assertEqual(self.weights.tolist(), [1, 0.5, 1, 0.5])   # 1 and 3 are also used outside

    def test_identity_changes_nothing(self):
        before, after = ht.apply(self.mesh.vertices, self.index, self.weights, ht.Adjust(), (0, 0, 0))
        for key in before:
            self.assertTrue(np.array_equal(before[key], after[key]))
        self.assertEqual(ht.entry(self.mesh, self.index, self.weights, ht.Adjust(), (0, 0, 0)), [])

    def test_shift_moves_only_group_vertices_by_weight(self):
        before, after = ht.apply(self.mesh.vertices, self.index, self.weights, ht.Adjust(dx=0.004), (0, 0, 0))
        moved = (after['position'] - before['position'])[:, 0]
        np.testing.assert_allclose(moved, [0.004, 0.002, 0.004, 0.002, 0, 0], atol=1e-7)
        self.assertTrue(np.array_equal(self.mesh.vertices['uv0'], np.zeros((6, 2), np.float16)))

    def test_inputs_are_limited(self):
        before, after = ht.apply(self.mesh.vertices, self.index, np.ones(4), ht.Adjust(dy=9, scale=50), (0, 0, 0))
        self.assertLessEqual(abs((after['position'] - before['position'])[0, 1]), 0.005 + 1e-6)
        self.assertEqual(ht.Adjust(scale=50).clamped().scale, 1.05)

    def test_turn_rotates_normals_and_keeps_length(self):
        _, after = ht.apply(self.mesh.vertices, self.index, np.ones(4), ht.Adjust(turn_y=5), (0, 0, 0))
        n = after['normal'][0, :3].astype(np.float64)
        self.assertAlmostEqual(float(np.linalg.norm(n)), 1.0, places=2)
        self.assertAlmostEqual(float(n[0]), 0.0872, places=3)        # (0,0,1) turned 5 deg about y
        self.assertEqual(float(after['normal'][0, 3]), 1.0)          # w column untouched

    def test_entry_writes_and_undo_form_restores(self):
        original = {k: v.copy() for k, v in self.mesh.vertices.items()}
        done = ht.entry(self.mesh, self.index, self.weights, ht.Adjust(dz=0.01, scale=1.2, turn_x=10), (0.5, 0.5, 0))
        (m, before, after), = done
        self.assertFalse(np.array_equal(self.mesh.vertices['position'], original['position']))
        self.assertEqual(self.mesh.vertices['position'].shape, original['position'].shape)
        self.mesh.vertices.update({k: v.copy() for k, v in before.items()})      # what Sculptor.undo does
        for key in original:
            self.assertTrue(np.array_equal(self.mesh.vertices[key], original[key]))

    def test_pivot_is_box_centre(self):
        np.testing.assert_allclose(ht.pivot_of(self.mesh.vertices['position'], self.index), [0.5, 0.5, 0])


class SkinGapTests(TestCase):
    def setUp(self):
        # skin = the plane z = 0; "beard" vertices stand on it: root at gap 0, tip 10 mm above it
        grid = np.array([[x, y, 0] for x in np.linspace(-0.05, 0.05, 21) for y in np.linspace(-0.05, 0.05, 21)])
        self.skin = grid
        pos = np.array([[0, 0, 0.0], [0, 0, 0.005], [0, 0, 0.010]], np.float32)   # straight above a skin point
        self.vertices = {'position': pos.copy(), 'normal': np.tile(np.array([0, 0, 1, 1], np.float16), (3, 1))}
        self.index = np.arange(3)
        self.gap = ht.skin_gap(pos, self.skin)

    def test_gap_and_reach_weights(self):
        np.testing.assert_allclose(self.gap, [0, 0.005, 0.010], atol=1e-9)
        w = ht.reach_weights(np.ones(3), self.gap)
        self.assertEqual(float(w[0]), 0.0)
        self.assertEqual(float(w[2]), 1.0)
        self.assertTrue(0 < float(ht.reach_weights([1], [0.0015])[0]) < 1)
        self.assertIsNone(ht.skin_gap(self.vertices['position'], None))

    def test_roots_stay_on_the_skin(self):
        w = ht.reach_weights(np.ones(3), self.gap)
        _, after, info = ht.apply_limited(self.vertices, self.index, w, ht.Adjust(scale=1.05), (0, 0, 0.005),
                                          self.skin, self.gap, budget=1.0)
        self.assertEqual(float(after['position'][0, 2]), 0.0)
        self.assertGreater(float(after['position'][2, 2]), 0.010)

    def test_budget_limits_growth_of_the_distance(self):
        w = np.ones(3)
        _, after, info = ht.apply_limited(self.vertices, self.index, w, ht.Adjust(dz=0.005), (0, 0, 0),
                                          self.skin, self.gap, budget=0.002)
        grown = ht.skin_gap(after['position'][:, :3], self.skin) - self.gap
        self.assertLessEqual(float(grown.max()), 0.002 * 1.05)
        self.assertLess(info['factor'], 1.0)
        self.assertGreater(info['factor'], 0.2)

    def test_without_skin_it_behaves_like_apply(self):
        w = np.ones(3)
        a = ht.apply(self.vertices, self.index, w, ht.Adjust(dz=0.004), (0, 0, 0))[1]['position']
        b = ht.apply_limited(self.vertices, self.index, w, ht.Adjust(dz=0.004), (0, 0, 0))[1]['position']
        self.assertTrue(np.array_equal(a, b))
