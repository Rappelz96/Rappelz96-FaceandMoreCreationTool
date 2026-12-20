"""Move, scale and turn one hair or beard group of a mesh (pure arithmetic, no UI, no files).

A group is a set of triangles of one mesh (hair_parts).  Its vertices are shifted/scaled/turned about a
pivot; vertices that the group shares with other triangles of the mesh only move half as far, so no gap
opens at the border.  The number of vertices and triangles never changes; only the position, normal and
tangent columns are rewritten.  The result is an undo entry `(mesh, before, after)` in the same form the
Sculptor uses for brush strokes."""
from dataclasses import dataclass

import numpy as np

# Hair and beard are skinned to bones: in the game a larger change makes cards stand off the face (a +5 %
# test already let the moustache end hang away), so only small adjustments are offered.
LIMITS = dict(dx=(-0.005, 0.005), dy=(-0.005, 0.005), dz=(-0.005, 0.005), scale=(0.95, 1.05),
              turn_x=(-5.0, 5.0), turn_y=(-5.0, 5.0))
BORDER_WEIGHT = 0.5
COLUMNS = ('position', 'normal', 'tangent')


@dataclass(frozen=True)
class Adjust:
    """Shift in metres (dx, dy, dz), uniform scale, and turns in degrees about the x and y axes."""
    dx: float = 0.0
    dy: float = 0.0
    dz: float = 0.0
    scale: float = 1.0
    turn_x: float = 0.0
    turn_y: float = 0.0

    def clamped(self):
        return Adjust(**{k: float(np.clip(getattr(self, k), *LIMITS[k])) for k in LIMITS})

    @property
    def identity(self):
        return self.clamped() == Adjust()

    def rotation(self):
        ax, ay = np.radians([self.turn_x, self.turn_y])
        cx, sx, cy, sy = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay)
        about_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        about_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        return about_y @ about_x


def group_vertices(triangles, mask):
    """Vertex indices used by the group's triangles, and a weight per vertex of the whole mesh:
    1 inside the group, BORDER_WEIGHT where a triangle outside the group uses the vertex too."""
    triangles = np.asarray(triangles, np.int64)
    mask = np.asarray(mask, bool)
    inside = np.unique(triangles[mask])
    outside = np.unique(triangles[~mask]) if (~mask).any() else np.empty(0, np.int64)
    weights = np.ones(len(inside))
    weights[np.isin(inside, outside)] = BORDER_WEIGHT
    return inside, weights


def pivot_of(positions, index):
    """Centre of the group's bounding box."""
    p = np.asarray(positions, np.float64)[index]
    return (p.min(0) + p.max(0)) / 2


def apply(vertices, index, weights, adjust, pivot):
    """Return `(before, after)` dicts of the changed columns for the vertices `index` of one mesh.

    `vertices` is the mesh's vertex dict; it is not modified."""
    adjust = adjust.clamped()
    before = {key: vertices[key].copy() for key in COLUMNS if key in vertices}
    after = {key: value.copy() for key, value in before.items()}
    if adjust.identity or len(index) == 0:
        return before, after
    rot = adjust.rotation()
    pivot = np.asarray(pivot, np.float64)
    shift = np.array([adjust.dx, adjust.dy, adjust.dz])
    w = np.asarray(weights, np.float64)[:, None]
    p = before['position'][index, :3].astype(np.float64)
    moved = (p - pivot) @ rot.T * adjust.scale + pivot + shift
    after['position'][index, :3] = (p + w * (moved - p)).astype(after['position'].dtype)
    for key in ('normal', 'tangent'):
        if key not in before:
            continue
        v = before[key][index, :3].astype(np.float64)
        turned = v @ rot.T
        mixed = v + w * (turned - v)
        length = np.linalg.norm(mixed, axis=1, keepdims=True)
        mixed = np.where(length > 1e-9, mixed / np.where(length > 1e-9, length, 1), v)
        after[key][index, :3] = mixed.astype(after[key].dtype)
    return before, after


def entry(mesh, index, weights, adjust, pivot):
    """Compute the change for `mesh`, write it into the mesh and return the undo entry
    `[(mesh, before, after)]` (empty list when nothing changed)."""
    before, after = apply(mesh.vertices, index, weights, adjust, pivot)
    if all(np.array_equal(before[k], after[k]) for k in before):
        return []
    for key, value in after.items():
        mesh.vertices[key] = value
    return [(mesh, before, after)]
