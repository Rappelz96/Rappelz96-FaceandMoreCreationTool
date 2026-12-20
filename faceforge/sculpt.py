"""MOVE brush on the meshes of an opened face, without any GUI code.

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
    before the stroke) share it, so seams stay smooth."""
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
        self.saved_state = 0        # id of the history entry that is on disk

    @property
    def modified(self):
        return (id(self.undo_stack[-1]) if self.undo_stack else 0) != self.saved_state

    # ------------------------------------------------------------- stroke
    def begin(self, point, radius, strength=1.0, falloff=0.5, only=None):
        """Start a stroke at a picked point.  only: (model, mesh index) to
        restrict it to one mesh.  Returns the number of vertices in reach."""
        self.cancel()
        touched = []
        count = 0
        for name, index, mesh in self.meshes:
            if only is not None and (name, index) != only:
                continue
            start = mesh.vertices['position'].copy()
            pos = start.astype(np.float64)
            weights = falloff_weights(np.linalg.norm(pos - point, axis=1), radius, falloff)
            chosen = np.flatnonzero(weights > 0)
            if not len(chosen):
                continue
            moved = np.zeros(len(pos), bool)
            moved[chosen] = True
            faces = mesh.triangles.astype(np.int64)
            near = faces[moved[faces].any(1)]
            _, groups = np.unique(np.round(pos, 6), axis=0, return_inverse=True)
            before = {key: mesh.vertices[key].copy() for key in ('position', 'normal', 'tangent')
                      if key in mesh.vertices}
            touched.append(dict(model=name, index=index, mesh=mesh, chosen=chosen, weights=weights,
                                pos=pos, faces=faces, near=near, groups=groups.ravel(), before=before))
            count += len(chosen)
        if count:
            self.stroke = dict(touched=touched, radius=radius, strength=float(np.clip(strength, 0, 1)),
                               factor=0.0)
        return count

    def drag(self, vector):
        """Move by `vector` (world space, measured from the start of the
        stroke).  Returns the share of the drag that was applied: below 1 when
        limited to protect the mesh."""
        stroke = self.stroke
        if stroke is None:
            return 0.0
        move = np.asarray(vector, np.float64) * stroke['strength']
        length = np.linalg.norm(move)
        factor = min(1.0, MAX_DRAG * stroke['radius'] / length) if length else 1.0
        for _ in range(12):
            if all(self._sound(t, move * factor) for t in stroke['touched']):
                break
            factor *= 0.7
        else:
            factor = 0.0
        stroke['factor'] = factor
        for t in stroke['touched']:
            self._apply(t, move * factor)
        self._publish()
        return factor

    @staticmethod
    def _positions(t, move):
        pos = t['pos'].copy()
        pos[t['chosen']] += t['weights'][t['chosen'], None] * move
        return pos

    def _sound(self, t, move):
        """No triangle flips or collapses."""
        old = _cross(t['pos'], t['near'])
        new = _cross(self._positions(t, move), t['near'])
        area = np.linalg.norm(old, axis=1)
        real = area > 1e-12
        return bool(((old * new).sum(1)[real] >= MIN_AREA * area[real] ** 2).all())

    def _apply(self, t, move):
        mesh, before = t['mesh'], t['before']
        if not np.any(move):
            mesh.vertices.update({key: value.copy() for key, value in before.items()})
            return
        pos = self._positions(t, move)
        stored = before['position'].copy()
        stored[t['chosen']] = pos[t['chosen']]
        mesh.vertices['position'] = stored
        if 'normal' not in before:
            return
        old = _surface_normals(t['pos'], t['faces'], t['groups'])
        new = _surface_normals(pos, t['faces'], t['groups'])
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
        if stroke is None or not stroke['factor']:
            return False
        entry = [(t['mesh'], t['before'], {k: t['mesh'].vertices[k].copy() for k in t['before']})
                 for t in stroke['touched']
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
        for t in stroke['touched']:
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
