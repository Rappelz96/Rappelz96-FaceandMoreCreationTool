import unittest
from pesfmt import FaceDiff
from faceforge.eye_model import EyeState, diagnose
from faceforge.editor import History


def blank_diff():
    d = bytearray(0x200)
    d[:4] = FaceDiff.MAGIC
    d[4:8] = FaceDiff.VERSION.to_bytes(4, 'little')
    return FaceDiff(bytes(d))


class EyeModelTests(unittest.TestCase):
    def setUp(self):
        self.diff = blank_diff()
        self.state = EyeState((1.0, 1.0, 1.0), (0.004, -0.002, 0.006), (0.005, -0.002, -0.002),
                              (1.0, 2.0), (1.0, -1.0))

    def test_roundtrip_keeps_other_bytes(self):
        before = self.diff.to_bytes()
        self.state.apply_to(self.diff)
        got = EyeState.from_diff(self.diff)
        self.assertTrue(all(abs(a - b) < 1e-6 for a, b in zip(got.left_position, self.state.left_position)))
        changed = [i for i, (a, b) in enumerate(zip(before, self.diff.to_bytes())) if a != b]
        allowed = set()
        for o, n in ((0x08, 12), (0x14, 8), (0x20, 8), (0x150, 12), (0x160, 12)):
            allowed |= set(range(o, o + n))
        self.assertTrue(set(changed) <= allowed)

    def test_mirror_from_right_is_symmetric(self):
        s = self.state.mirror_from('right')
        self.assertEqual(diagnose(s.with_scale((1, 1, 1))), [])
        self.assertEqual(s.right_position, self.state.right_position)

    def test_average_symmetrizes(self):
        self.assertTrue(any(c == 'position_asymmetry' for c, _ in diagnose(self.state)))
        self.assertEqual(diagnose(self.state.average()), [])

    def test_shift_and_spread_keep_symmetry(self):
        s = self.state.mirror_from('right')
        s = s.shift_both(0.002, -0.001).spread(0.003).rotate_both(1.0, 2.0)
        self.assertEqual(diagnose(s), [])

    def test_out_of_range_reported(self):
        s = self.state.with_scale((2.0, 1.0, 1.0))
        self.assertIn('out_of_range', [c for c, _ in diagnose(s)])

    def test_undo_redo(self):
        h = History(self.state)
        h.record(self.state.average())
        self.assertEqual(h.undo(), self.state)
        self.assertEqual(h.redo(), self.state.average())


if __name__ == '__main__':
    unittest.main()
