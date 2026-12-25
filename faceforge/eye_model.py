"""Eye state shared by every eye editor: immutable values, symmetry, diagnostics.

Only the fields the native face_diff.bin supports are modelled (shared eye scale,
per-eye position, per-eye rotation x/y; the third rotation value is never
touched). The mirror rule comes from faceforge.geometry (measured, not verified
in game). Which world direction a positive Z offset means is UNVERIFIED, so
"spacing" is expressed as a mirrored Z offset and its sign is not interpreted.
"""
from dataclasses import dataclass, replace

import numpy as np

from pesfmt.face_diff import FaceDiff, FaceDiffError

from . import geometry

SCALE_RANGE = (0.50, 1.50)       # limits of the existing editor, not anatomical limits
ROTATION_RANGE = (-15.0, 15.0)
POSITION_RANGE = (-0.05, 0.05)

# Differences below these are reported as "symmetric". They only suppress noise
# from float32 storage; they are not anatomical limits.
POSITION_TOLERANCE = 0.0005
ROTATION_TOLERANCE = 0.5


@dataclass(frozen=True)
class EyeState:
    scale: tuple
    right_position: tuple
    left_position: tuple
    right_rotation: tuple      # (x, y)
    left_rotation: tuple

    @classmethod
    def from_diff(cls, diff):
        return cls(tuple(diff.eye_scale), tuple(diff.right_eye_position),
                   tuple(diff.left_eye_position),
                   tuple(diff.right_eye_rotation[:2]), tuple(diff.left_eye_rotation[:2]))

    def apply_to(self, diff):
        """Write into a FaceDiff; unknown bytes and the spin value stay as they are."""
        diff.eye_scale = self.scale
        diff.right_eye_position = self.right_position
        diff.left_eye_position = self.left_position
        diff.set_eye_rotation_xy('right', *self.right_rotation)
        diff.set_eye_rotation_xy('left', *self.left_rotation)
        return diff

    # ---- edits (each returns a new state)
    def mirror_from(self, side):
        """Make the other eye the mirror image of `side` ('right' or 'left')."""
        if side == 'right':
            return replace(self, left_position=geometry.mirror_eye_position(self.right_position),
                           left_rotation=geometry.mirror_eye_rotation(self.right_rotation + (0.0,))[:2])
        return replace(self, right_position=geometry.mirror_eye_position(self.left_position),
                       right_rotation=geometry.mirror_eye_rotation(self.left_rotation + (0.0,))[:2])

    def average(self):
        """Symmetrize by meeting in the middle (keeps the overall centre of both eyes)."""
        mr = geometry.mirror_eye_position(self.right_position)
        mrot = geometry.mirror_eye_rotation(self.right_rotation + (0.0,))[:2]
        pos_l = tuple((a + b) / 2 for a, b in zip(mr, self.left_position))
        rot_l = tuple((a + b) / 2 for a, b in zip(mrot, self.left_rotation))
        return replace(self, left_position=pos_l, right_position=geometry.mirror_eye_position(pos_l),
                       left_rotation=rot_l,
                       right_rotation=geometry.mirror_eye_rotation(rot_l + (0.0,))[:2])

    def spread(self, dz):
        """Mirrored Z offset: right Z += dz, left Z -= dz (sign meaning unverified)."""
        r, l = self.right_position, self.left_position
        return replace(self, right_position=(r[0], r[1], r[2] + dz),
                       left_position=(l[0], l[1], l[2] - dz))

    # ---- checks
    def out_of_range(self):
        issues = []
        for i, v in enumerate(self.scale):
            if not SCALE_RANGE[0] <= v <= SCALE_RANGE[1]:
                issues.append(('scale', 'xyz'[i], v, SCALE_RANGE))
        for side in ('right', 'left'):
            for i, v in enumerate(getattr(self, side + '_position')):
                if not POSITION_RANGE[0] <= v <= POSITION_RANGE[1]:
                    issues.append((side + '_position', 'xyz'[i], v, POSITION_RANGE))
            for i, v in enumerate(getattr(self, side + '_rotation')):
                if not ROTATION_RANGE[0] <= v <= ROTATION_RANGE[1]:
                    issues.append((side + '_rotation', 'xy'[i], v, ROTATION_RANGE))
        return issues


def diagnose(state):
    """Findings as (code, detail). Reports measured deviations only; no anatomical judgement."""
    out = []
    asym = geometry.eye_asymmetry(state.right_position, state.left_position,
                                  state.right_rotation + (0.0,), state.left_rotation + (0.0,))
    for axis, d in zip('xyz', asym['position']):
        if abs(d) > POSITION_TOLERANCE:
            out.append(('position_asymmetry', {'axis': axis, 'difference': d}))
    for axis, d in zip('xy', asym['rotation_deg'][:2]):
        if abs(d) > ROTATION_TOLERANCE:
            out.append(('rotation_asymmetry', {'axis': axis, 'difference': d}))
    for key, axis, value, limits in state.out_of_range():
        out.append(('out_of_range', {'field': key, 'axis': axis, 'value': value, 'limits': limits}))
    return out


# The game places the eyeballs from face_diff.bin, so they must move with reshaped lids or the player looks
# cross-eyed.  Checked in game on one face: the right eye's z moves it away from the nose when raised, the left
# eye's when lowered; 0.8 of the lid movement centres the iris.
FOLLOW = 0.8
FOLLOW_LIMIT = 0.008      # m: never follow further than this


def lid_points(head):
    """Copies of the eyelid line positions, to compare before and after a reshape."""
    return [np.array(p.pos) for p in head.parts if 'eyeline' in p.material.lower() and len(p.pos)]


def lid_shift(before, after):
    """{'right': dx, 'left': dx}: mean sideways movement of each eye's lid points in m; {} if not comparable."""
    if not before or [len(p) for p in before] != [len(p) for p in after]:
        return {}
    a, b = np.concatenate(before), np.concatenate(after)
    out = {}
    for side, sign in (('right', -1), ('left', 1)):
        near = (a[:, 0] * sign > 0.012) & (a[:, 0] * sign < 0.050)
        if near.sum() >= 8:
            out[side] = float((b[near, 0] - a[near, 0]).mean())
    return out


def follow_lids(data, shift):
    """face_diff.bin bytes with the eyeballs moved along with the lids; data must hold the values that fit the
    lids before the reshape.  Unsupported data and an unmoved eye stay as they are."""
    try:
        diff = FaceDiff(data)
        for side, dx in shift.items():
            x, y, z = getattr(diff, side + '_eye_position')
            dx = max(-FOLLOW_LIMIT, min(FOLLOW_LIMIT, dx))
            setattr(diff, side + '_eye_position', (x, y, z - FOLLOW * dx))
    except FaceDiffError:
        return bytes(data)
    return diff.to_bytes()
