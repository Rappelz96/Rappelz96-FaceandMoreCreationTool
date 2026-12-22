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
GAP_REACH = 0.003      # vertices closer than this to the skin keep (smoothly) their place: roots stay on the skin
GAP_BUDGET = 0.002     # the distance to the skin may grow by at most this much anywhere (metres)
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

    def scaled(self, factor):
        """The same adjustment taken `factor` (0..1) of the way from neutral."""
        return Adjust(dx=self.dx * factor, dy=self.dy * factor, dz=self.dz * factor,
                      scale=1 + (self.scale - 1) * factor, turn_x=self.turn_x * factor,
                      turn_y=self.turn_y * factor)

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


def skin_gap(points, skin_points, margin=0.02):
    """Distance of every point to the nearest skin point (None when there is no skin to measure against)."""
    points = np.asarray(points, np.float64)
    if skin_points is None or len(skin_points) == 0 or len(points) == 0:
        return None
    from .hair import _nearest
    low, high = points.min(0) - margin, points.max(0) + margin
    skin = np.asarray(skin_points, np.float64)
    near = skin[((skin >= low) & (skin <= high)).all(1)]
    return _nearest(points, near if len(near) else skin)[1]


def reach_weights(weights, gap, reach=GAP_REACH):
    """Border weights times a smooth 0..1 factor that is 0 on the skin and 1 from `reach` away."""
    t = np.clip(np.asarray(gap, np.float64) / reach, 0, 1)
    return np.asarray(weights, np.float64) * t * t * (3 - 2 * t)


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


def apply_limited(vertices, index, weights, adjust, pivot, skin=None, gap0=None, budget=GAP_BUDGET):
    """Like apply(), but takes the adjustment back far enough that no vertex gets more than `budget`
    farther from the skin than it was (`gap0` = distances before, from skin_gap()).
    Returns before, after and {'increase': largest growth in m, 'factor': share of the wish that was kept}."""
    adjust = adjust.clamped()
    before, after = apply(vertices, index, weights, adjust, pivot)
    info = dict(increase=0.0, factor=1.0)
    if skin is None or gap0 is None or adjust.identity:
        return before, after, info
    factor = 1.0
    for _ in range(5):
        now = skin_gap(after['position'][index, :3], skin)
        info['increase'] = float(max(0.0, (now - gap0).max())) if len(now) else 0.0
        if info['increase'] <= budget * 1.02:
            break
        factor *= budget / info['increase'] * 0.98
        before, after = apply(vertices, index, weights, adjust.scaled(factor), pivot)
    info['factor'] = factor
    return before, after, info


def entry(mesh, index, weights, adjust, pivot):
    """Compute the change for `mesh`, write it into the mesh and return the undo entry
    `[(mesh, before, after)]` (empty list when nothing changed)."""
    before, after = apply(mesh.vertices, index, weights, adjust, pivot)
    if all(np.array_equal(before[k], after[k]) for k in before):
        return []
    for key, value in after.items():
        mesh.vertices[key] = value
    return [(mesh, before, after)]


FIT_CAP = 0.010        # a gap larger than this counts as 10 mm (long hair hangs free on purpose)
FIT_POINTS = 1500      # vertices per group used while searching


def fit_cost(targets, adjust, pivot):
    """Mean distance to the skin (capped at FIT_CAP) of the vertices that may move, over all targets.
    A target is (vertices, index, weights, skin); the lower the cost, the closer the group sits to the head."""
    total, count = 0.0, 0
    for vertices, index, weights, skin in targets:
        _before, after = apply(vertices, index, weights, adjust, pivot)
        gap = skin_gap(after['position'][index, :3], skin)
        if gap is None:
            continue
        movable = np.asarray(weights) > 1e-6
        total += float(np.minimum(gap[movable], FIT_CAP).sum())
        count += int(movable.sum())
    return total / count if count else 0.0


def auto_adjust(targets, pivot, rounds=4):
    """One-click fit: the Adjust (inside LIMITS) that brings the free parts of the group closest to the skin.

    targets: [(vertices, index, weights, skin)] with the weights from reach_weights(), so vertices on the skin
    stay out of the search.  Returns ``(Adjust, {'before': cost, 'after': cost})`` in metres; the result is
    never worse than the neutral adjustment.  Coordinate search, no randomness: the same input gives the same output."""
    search = []
    for vertices, index, weights, skin in targets:
        index, weights = np.asarray(index), np.asarray(weights)
        if len(index) > FIT_POINTS:
            keep = np.linspace(0, len(index) - 1, FIT_POINTS).astype(int)
            index, weights = index[keep], weights[keep]
        search.append((vertices, index, weights, skin))
    best = Adjust()
    cost = start = fit_cost(search, best, pivot)
    steps = {k: (hi - lo) / 4 for k, (lo, hi) in LIMITS.items()}
    for _ in range(rounds):
        for key in LIMITS:
            for sign in (1, -1):
                value = getattr(best, key) + sign * steps[key]
                trial = Adjust(**{**best.__dict__, key: value}).clamped()
                trial_cost = fit_cost(search, trial, pivot)
                if trial_cost < cost - 1e-7:
                    best, cost = trial, trial_cost
                    break
        steps = {k: v / 2 for k, v in steps.items()}
    return best, {'before': start, 'after': cost}
