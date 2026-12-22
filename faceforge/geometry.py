"""Shared coordinate conventions and transforms for face geometry.

Measured on 30 native PES faces (smokepatch fa1, v0.66 inventory):
  * units: metres (head ~0.20 wide, ~0.43 tall); world Y is up (head 1.38-1.83).
  * X is the lateral axis; the head mirror plane is x = 0 (|x0| <= 0.002 on 30/30 faces).
  * +Z is the face front (head spans z -0.04 .. +0.19; the nose side is positive).
Eye parameters in face_diff.bin are bone-local, not world values. In the sample
the right/left pair satisfied: position (x, y, z) <-> (x, y, -z) and
rotation (rx, ry, rz) <-> (rx, -ry, rz). rz was 0 in every sample, so the rz
rule is UNVERIFIED, and none of this is verified in game.
"""
import numpy as np

MIRROR_X = 0.0          # measured plane, use estimate_mirror_x() for a specific face


def estimate_mirror_x(points, search=0.02, steps=41, sample=1200):
    """x of the plane that best maps the point set onto itself (mean nearest distance)."""
    p = np.asarray(points, float)
    s = p[::max(1, len(p) // sample)]
    ref = s[::3]
    best = None
    for x0 in np.linspace(-search, search, steps):
        m = s.copy()
        m[:, 0] = 2 * x0 - m[:, 0]
        d = np.sqrt(((m[:, None, :] - ref[None, :, :]) ** 2).sum(2)).min(1).mean()
        if best is None or d < best[0]:
            best = (d, x0)
    return float(best[1]), float(best[0])


def mirror_points(points, x0=MIRROR_X):
    p = np.array(points, float, copy=True)
    p[..., 0] = 2 * x0 - p[..., 0]
    return p


def mirror_eye_position(pos):
    """Bone-local eye position of the opposite eye (measured rule, see module doc)."""
    x, y, z = pos
    return (x, y, -z)


def mirror_eye_rotation(rot):
    x, y, z = rot
    return (x, -y, z)


def eye_asymmetry(right_pos, left_pos, right_rot, left_rot):
    """Deviation from the mirror rule: 0 means perfectly symmetric."""
    dp = np.asarray(left_pos, float) - np.asarray(mirror_eye_position(right_pos), float)
    dr = np.asarray(left_rot, float) - np.asarray(mirror_eye_rotation(right_rot), float)
    return {'position': tuple(dp), 'rotation_deg': tuple(dr)}


def rotation_matrix(rx=0.0, ry=0.0, rz=0.0, degrees=True):
    """Rotation about X, then Y, then Z (matrix = Rz @ Ry @ Rx)."""
    if degrees:
        rx, ry, rz = np.radians((rx, ry, rz))
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


def transform_about(points, pivot, scale=1.0, rotation=(0, 0, 0), translation=(0, 0, 0)):
    """Scale and rotate around pivot, then translate; the pivot itself only moves by translation."""
    p = np.asarray(points, float)
    c = np.asarray(pivot, float)
    r = rotation_matrix(*rotation)
    return (p - c) * scale @ r.T + c + np.asarray(translation, float)


# Eye offsets of face_diff.bin -> world direction. Observed on face 125831 (+0.01 per axis,
# one face, game screenshots): +Y moved both eyes backwards (confirmed), +Z moved the right
# eye towards the nose and, with a negative sign, the left one as well; +X was read from
# the image as "up" (UNCONFIRMED). World: X lateral (left eye +x), Y up, Z front.
FALLBACK_EYE_WORLD = {'right': (-0.028, 1.6968, 0.1380), 'left': (0.028, 1.6968, 0.1380)}


def eye_offset_to_world(offset):
    """Bone-local face_diff offset (x, y, z) as a world displacement in metres (assumed unit)."""
    x, y, z = offset
    return (z, x, -y)
