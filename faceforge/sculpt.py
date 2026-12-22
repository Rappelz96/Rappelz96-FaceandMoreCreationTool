"""MOVE, SMOOTH, INFLATE and FLATTEN brushes on the meshes of an opened face, without any GUI code.

Only positions, normals and tangents of the decoded FMDL meshes change; UVs,
colours, bone indices and weights, materials and unknown data stay as they are.
The displacement depends only on a vertex's position, so vertices that share a
position (UV seams, neighbouring meshes, eyelashes) move together.
"""
from pathlib import Path
import shutil

import numpy as np

from pesfmt import FaceFpk

UNDO_LIMIT = 50
MAX_DRAG = 0.5          # longest drag, as a part of the brush radius
MIN_AREA = 0.1          # a triangle keeps at least this part of its area
BRUSHES = ('move', 'smooth', 'inflate', 'flatten')
MIRROR = np.array((-1.0, 1.0, 1.0))     # PES heads are centred on x = 0
SMOOTH_PASSES = 4       # neighbour averaging steps per dab


def view_frame(center, span, camera):
    """(rotation, frame centre in view space) as Scene.render uses them."""
    rotation = camera.rotation()
    middle = (center @ rotation.T)[:2] - np.array((camera.pan_x, -camera.pan_y)) * span
    return rotation, middle


def to_screen(points, center, span, camera, side):
    """Pixel positions of world points in a square picture of `side` pixels."""
    rotation, middle = view_frame(center, span, camera)
    view = np.asarray(points) @ rotation.T
    return (view[..., :2] - middle) * (side * camera.zoom / span) * [1, -1] + side / 2


def drag_vector(dx, dy, span, camera, side):
    """World-space vector of a mouse drag of (dx, dy) pixels in the view plane."""
    scale = span / (camera.zoom * side)
    return np.array((dx * scale, -dy * scale, 0.0)) @ camera.rotation()


def pick(pos, faces, center, span, camera, side, x, y):
    """(world point, unit normal, triangle) of the nearest surface under the
    pixel (x, y), or None."""
    xy = to_screen(pos, center, span, camera, side)
    a, b, c = (xy[faces[:, i]] for i in range(3))
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(den) > 1e-9
    safe = np.where(ok, den, 1)
    l0 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / safe
    l1 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / safe
    weights = np.stack((l0, l1, 1 - l0 - l1), 1)
    hit = np.flatnonzero(ok & (weights >= -1e-6).all(1))
    if not len(hit):
        return None
    points = np.einsum('nk,nkd->nd', weights[hit], pos[faces[hit]])
    nearest = int(np.argmax((points @ camera.rotation().T)[:, 2]))
    tri = pos[faces[hit[nearest]]]
    normal = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    normal /= np.linalg.norm(normal) or 1
    if (normal @ camera.rotation().T)[2] < 0:
        normal = -normal
    return points[nearest], normal, int(hit[nearest])


def ring(point, normal, radius, segments=40):
    """Closed circle of `radius` around point, lying on the surface plane."""
    helper = np.array((0.0, 1.0, 0.0) if abs(normal[1]) < 0.9 else (1.0, 0.0, 0.0))
    u = np.cross(normal, helper)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    angle = np.linspace(0, 2 * np.pi, segments + 1)
    return point + radius * (np.cos(angle)[:, None] * u + np.sin(angle)[:, None] * v)


def falloff_weights(distance, radius, falloff):
    """1 at the centre, 0 at the radius.  falloff 0..1: flat ... pointed."""
    inside = np.clip(1 - (distance / radius) ** 2, 0, 1)
    return np.where(distance < radius, inside ** (0.5 + 3.5 * float(np.clip(falloff, 0, 1))), 0.0)


def _cross(pos, faces):
    tri = pos[faces]
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-20)


def _surface_normals(pos, faces, groups):
    """Area-weighted normal per vertex; vertices of one group (same position
    before the stroke) share it, so seams stay smooth.  faces index pos."""
    total = np.zeros((groups.max() + 1, 3))
    cross = _cross(pos, faces)
    for k in range(3):
        np.add.at(total, groups[faces[:, k]], cross)
    return _unit(total)[groups]


def _turn(vectors, old, new):
    """Rotate vectors by the rotation that takes unit vectors old to new."""
    axis = np.cross(old, new)
    cos = (old * new).sum(1, keepdims=True)
    return (vectors * cos + np.cross(axis, vectors)
            + axis * (axis * vectors).sum(1, keepdims=True) / np.maximum(1 + cos, 1e-6))


class Sculptor:
    """Strokes with undo/redo on the meshes of one Scene (model_viewer)."""

    def __init__(self, scene):
        self.scene = scene
        self.face = scene.head.face
        self.meshes = [(name, i, mesh) for name in self.face.model_names()
                       for i, mesh in enumerate(self.face.model(name).meshes)]
        self.undo_stack, self.redo_stack = [], []
        self.stroke = None
        self.frozen = []            # (centre, radius) spheres: no brush moves anything inside them (mask)
        self.saved_state = 0        # id of the history entry that is on disk

    @property
    def modified(self):
        return (id(self.undo_stack[-1]) if self.undo_stack else 0) != self.saved_state

    # ------------------------------------------------------------- stroke
    def begin(self, point, radius, strength=1.0, falloff=0.5, only=None, brush='move',
              symmetry=False):
        """Start a stroke at a picked point.  only: (model, mesh index) to
        restrict it to one mesh.  symmetry: work on both sides of x = 0.
        Brushes other than 'move' make their first dab at once.  Returns the
        number of vertices the stroke can reach."""
        self.cancel()
        if brush not in BRUSHES:
            raise ValueError(brush)
        items = []
        for name, index, mesh in self.meshes:
            if only is not None and (name, index) != only:
                continue
            before = {key: mesh.vertices[key].copy() for key in ('position', 'normal', 'tangent')
                      if key in mesh.vertices}
            items.append(dict(mesh=mesh, before=before, faces=mesh.triangles.astype(np.int64),
                              pos=before['position'].astype(np.float64)))
        if not items:
            return 0
        # All meshes welded by position, so seams cannot open.
        everything = np.concatenate([t['pos'] for t in items])
        _, first, weld = np.unique(np.round(everything, 6), axis=0, return_index=True,
                                   return_inverse=True)
        weld = weld.ravel()
        offset = 0
        for t in items:
            t['groups'] = weld[offset:offset + len(t['pos'])]
            offset += len(t['pos'])
        faces = np.concatenate([t['groups'][t['faces']] for t in items])
        stroke = dict(items=items, brush=brush, symmetry=bool(symmetry), radius=float(radius),
                      strength=float(np.clip(strength, 0, 1)), falloff=falloff,
                      start=everything[first], faces=faces, point=np.asarray(point, np.float64),
                      factor=0.0, frozen=list(self.frozen))
        stroke['current'] = stroke['start'].copy()
        sides = self._sides(stroke, stroke['point'])
        reach = np.zeros(len(first), bool)
        for side in sides:
            reach |= self._weights(stroke, stroke['start'], side) > 0
        if not reach.any():
            return 0
        if brush == 'smooth':
            edges = np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
            edges, uses = np.unique(edges, axis=0, return_counts=True)
            keep = edges[:, 0] != edges[:, 1]
            stroke['edges'] = edges[keep]
            border = np.zeros(len(first), bool)
            border[edges[keep & (uses == 1)].ravel()] = True
            stroke['border'] = border
        self.stroke = stroke
        if brush != 'move':
            self.dab(point)
        return int(reach[weld].sum())

    # ------------------------------------------------------------- mask
    def freeze(self, point, radius, symmetry=False):
        """Protect the area around `point` (and its mirror image) from all brushes."""
        for p in ([point, np.asarray(point) * MIRROR] if symmetry else [point]):
            self.frozen.append((np.asarray(p, np.float64).copy(), float(radius)))

    def unfreeze(self, point, radius, symmetry=False):
        """Remove every protected sphere that touches the brush circle; returns how many were removed."""
        centres = [np.asarray(point, np.float64)] + ([np.asarray(point) * MIRROR] if symmetry else [])
        keep = [(c, r) for c, r in self.frozen
                if all(np.linalg.norm(c - q) > r + radius for q in centres)]
        removed = len(self.frozen) - len(keep)
        self.frozen = keep
        return removed

    @staticmethod
    def _sides(stroke, point):
        return [point, point * MIRROR] if stroke['symmetry'] else [point]

    @staticmethod
    def _weights(stroke, pos, centre):
        w = falloff_weights(np.linalg.norm(pos - centre, axis=1), stroke['radius'], stroke['falloff'])
        for c, r in stroke.get('frozen', ()):
            t = np.clip((np.linalg.norm(pos - c, axis=1) / r - 0.7) / 0.3, 0, 1)       # 0 inside 70 %, 1 outside r
            w = w * (t * t * (3 - 2 * t))
        return w

    @staticmethod
    def _blend(weights, moves):
        """Join the two mirrored sides: where both reach, their average at the
        stronger weight, so the centre line is not moved twice."""
        if len(weights) == 1:
            return moves[0]
        total = weights[0] + weights[1]
        share = np.where(total > 0, np.maximum(*weights) / np.maximum(total, 1e-20), 0)
        return (moves[0] + moves[1]) * share[:, None]

    def drag(self, vector):
        """MOVE: shift by `vector` (world space, measured from the start of the
        stroke).  Returns the share of the drag that was applied: below 1 when
        limited to protect the mesh."""
        stroke = self.stroke
        if stroke is None or stroke['brush'] != 'move':
            return 0.0
        move = np.asarray(vector, np.float64) * stroke['strength']
        length = np.linalg.norm(move)
        limit = min(1.0, MAX_DRAG * stroke['radius'] / length) if length else 1.0
        start = stroke['start']
        sides = self._sides(stroke, stroke['point'])
        weights = [self._weights(stroke, start, side) for side in sides]
        moves = [w[:, None] * (move * (MIRROR if k else 1)) for k, w in enumerate(weights)]
        return self._commit(start, self._blend(weights, moves) * limit) * limit

    def dab(self, point):
        """SMOOTH, INFLATE, FLATTEN: one application at a surface point."""
        stroke = self.stroke
        if stroke is None or stroke['brush'] == 'move':
            return 0.0
        pos = stroke['current']
        sides = self._sides(stroke, np.asarray(point, np.float64))
        weights = [self._weights(stroke, pos, side) * stroke['strength'] for side in sides]
        brush = stroke['brush']
        if brush == 'smooth':
            a, b = stroke['edges'].T
            count = np.zeros(len(pos))
            np.add.at(count, a, 1)
            np.add.at(count, b, 1)
            held = stroke['border'] | (count == 0)
            moves = []
            for w in weights:
                smoothed = pos.copy()
                for _ in range(SMOOTH_PASSES):
                    total = np.zeros_like(pos)
                    np.add.at(total, a, smoothed[b])
                    np.add.at(total, b, smoothed[a])
                    step = 0.6 * w[:, None] * (total / np.maximum(count, 1)[:, None] - smoothed)
                    step[held] = 0
                    smoothed += step
                moves.append(smoothed - pos)
        else:
            normals = _surface_normals(pos, stroke['faces'], np.arange(len(pos)))
            if brush == 'inflate':
                moves = [w[:, None] * normals * (0.06 * stroke['radius']) for w in weights]
            else:
                moves = []
                for w in weights:
                    total = w.sum()
                    if not total:
                        moves.append(np.zeros_like(pos))
                        continue
                    centre = (w[:, None] * pos).sum(0) / total
                    axis = _unit((w[:, None] * normals).sum(0))
                    moves.append(-w[:, None] * ((pos - centre) @ axis)[:, None] * axis)
        move = self._blend(weights, moves)
        # No vertex travels further than half a brush radius in one stroke.
        offset = pos + move - stroke['start']
        length = np.linalg.norm(offset, axis=1, keepdims=True)
        offset *= np.minimum(1, MAX_DRAG * stroke['radius'] / np.maximum(length, 1e-20))
        return self._commit(pos, stroke['start'] + offset - pos)

    def _commit(self, base, move):
        """Apply base + move, shortened until no triangle folds."""
        stroke = self.stroke
        start, faces = stroke['start'], stroke['faces']
        factor = 1.0
        old = _cross(start, faces)
        area = np.linalg.norm(old, axis=1)
        real = area > 1e-12
        for _ in range(12):
            new = _cross(base + move * factor, faces)
            if ((old * new).sum(1)[real] >= MIN_AREA * area[real] ** 2).all():
                break
            factor *= 0.7
        else:
            factor = 0.0
        stroke['current'] = base + move * factor
        stroke['factor'] = factor
        for item in stroke['items']:
            self._apply(item, (stroke['current'] - start)[item['groups']])
        self._publish()
        return factor

    def _apply(self, t, offset):
        mesh, before = t['mesh'], t['before']
        moved = np.any(np.abs(offset) > 1e-9, axis=1)
        if not moved.any():
            mesh.vertices.update({key: value.copy() for key, value in before.items()})
            return
        pos = t['pos'] + np.where(moved[:, None], offset, 0)
        stored = before['position'].copy()
        stored[moved] = pos[moved]
        mesh.vertices['position'] = stored
        if 'normal' not in before:
            return
        near = t['faces'][moved[t['faces']].any(1)]
        old = _surface_normals(t['pos'], near, t['groups'])
        new = _surface_normals(pos, near, t['groups'])
        changed = np.flatnonzero((np.abs(new - old) > 1e-7).any(1))
        for key in ('normal', 'tangent'):
            if key not in before:
                continue
            column = before[key].copy()
            turned = _turn(column[changed, :3].astype(np.float64), old[changed], new[changed])
            column[changed, :3] = turned.astype(column.dtype)
            mesh.vertices[key] = column

    def end(self):
        """Finish the stroke and put it on the undo stack."""
        stroke, self.stroke = self.stroke, None
        if stroke is None:
            return False
        entry = [(t['mesh'], t['before'], {k: t['mesh'].vertices[k].copy() for k in t['before']})
                 for t in stroke['items']
                 if not np.array_equal(t['before']['position'], t['mesh'].vertices['position'])]
        if not entry:
            return False
        self.undo_stack.append(entry)
        del self.undo_stack[:-UNDO_LIMIT]
        self.redo_stack.clear()
        return True

    def cancel(self):
        """Drop the running stroke without leaving any change."""
        stroke, self.stroke = self.stroke, None
        if stroke is None:
            return
        for t in stroke['items']:
            t['mesh'].vertices.update({key: value.copy() for key, value in t['before'].items()})
        self._publish()

    def _restore(self, source, target, which):
        self.cancel()
        if not source:
            return False
        entry = source.pop()
        for item in entry:
            item[0].vertices.update({key: value.copy() for key, value in item[which].items()})
        target.append(entry)
        self._publish()
        return True

    def undo(self):
        return self._restore(self.undo_stack, self.redo_stack, 1)

    def redo(self):
        return self._restore(self.redo_stack, self.undo_stack, 2)

    def _publish(self):
        """Hand new arrays to the renderer; nothing is changed in place, so a
        render running in another thread keeps a consistent picture."""
        for part in self.scene.head.parts:
            mesh = self.face.model(part.model).meshes[part.mesh]
            part.pos = mesh.positions().astype(np.float64)
            part.nrm = _unit(mesh.normals().astype(np.float64))
        self.scene.pos, self.scene.nrm = self.scene.head.stacked()[:2]
        refresh = getattr(self.scene, 'refresh_groups', None)
        if refresh:
            refresh()

    # ------------------------------------------------------------- saving
    def _grow_bounds(self):
        """Widen the stored boxes where vertices now reach outside them."""
        for name in self.face.model_names():
            model = self.face.model(name)
            for k, (low, high) in model.computed_bounds().items():
                box = model.bounding_boxes[k]
                box.max = tuple(max(a, float(b)) for a, b in zip(box.max[:3], high)) + (box.max[3],)
                box.min = tuple(min(a, float(b)) for a, b in zip(box.min[:3], low)) + (box.min[3],)

    def save_copy(self, destination):
        """Write the sculpted face as a new copy and return the written file.

        A face folder is copied completely into the empty or new folder
        `destination`; a single FPK/FMDL is written to the new file
        `destination`.  Nothing that exists is overwritten."""
        self.end()
        source, destination = Path(self.scene.folder), Path(destination)
        here, there = source.resolve(), destination.resolve()
        if there == here or here in there.parents:
            raise FileExistsError(str(destination))
        self._grow_bounds()
        data = (self.face.to_bytes() if isinstance(self.face, FaceFpk)
                else self.face.mesh.to_bytes())
        if source.is_dir():
            if destination.exists() and any(destination.iterdir()):
                raise FileExistsError(str(destination))
            shutil.copytree(source, destination, dirs_exist_ok=True)
            target = destination / self.scene.file.relative_to(source)
            target.write_bytes(data)
        else:
            target = destination
            with target.open('xb') as output:
                output.write(data)
        if target.read_bytes() != data:
            raise OSError(f'{target}: verification failed')
        self.saved_state = id(self.undo_stack[-1]) if self.undo_stack else 0
        return target
