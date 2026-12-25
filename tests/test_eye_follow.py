"""The eyeballs follow reshaped eyelids, or the player looks cross-eyed in the game."""
import struct
import unittest
from types import SimpleNamespace

import numpy as np

from faceforge import eye_model
from pesfmt.face_diff import FaceDiff


def diff(z_right=-0.0026, z_left=-0.0026):
    data = bytearray(0x170)
    data[:4] = b'FACE'
    struct.pack_into('<I', data, 4, 5)
    struct.pack_into('<3f', data, 0x150, 0.001, 0.002, z_right)
    struct.pack_into('<3f', data, 0x160, 0.001, 0.002, z_left)
    return bytes(data)


def head(right_dx=0.0, left_dx=0.0):
    x = np.linspace(0.015, 0.045, 10)
    pos = np.zeros((20, 3))
    pos[:, 0] = np.concatenate([-x + right_dx, x + left_dx])
    return SimpleNamespace(parts=[SimpleNamespace(material='eyeline_SG', pos=pos)])


class EyeFollowTest(unittest.TestCase):
    def test_measured_face_gets_the_values_checked_in_game(self):
        shift = eye_model.lid_shift(eye_model.lid_points(head()), eye_model.lid_points(head(-0.0063, 0.0008)))
        self.assertAlmostEqual(shift['right'], -0.0063)
        self.assertAlmostEqual(shift['left'], 0.0008)
        moved = FaceDiff(eye_model.follow_lids(diff(), shift))
        self.assertAlmostEqual(moved.right_eye_position[2], 0.0024, places=4)      # outward: right +
        self.assertAlmostEqual(moved.left_eye_position[2], -0.0032, places=4)      # outward: left -
        self.assertAlmostEqual(moved.right_eye_position[0], 0.001)
        self.assertAlmostEqual(moved.right_eye_position[1], 0.002)

    def test_unmoved_or_unknown_stays_byte_for_byte(self):
        self.assertEqual(eye_model.follow_lids(diff(), {}), diff())
        self.assertEqual(eye_model.follow_lids(b'other', {'right': 0.005}), b'other')
        self.assertEqual(eye_model.lid_shift([], []), {})
        self.assertEqual(eye_model.lid_shift([np.zeros((3, 3))], [np.zeros((4, 3))]), {})

    def test_never_further_than_the_limit(self):
        moved = FaceDiff(eye_model.follow_lids(diff(0, 0), {'right': -0.05}))
        self.assertAlmostEqual(moved.right_eye_position[2], eye_model.FOLLOW * eye_model.FOLLOW_LIMIT)


if __name__ == '__main__':
    unittest.main()
