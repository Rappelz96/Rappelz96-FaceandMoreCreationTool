"""Hair Studio logic (no window): which styles the library offers, favourites, colour tuning and the face copy.

Everything works on the face library and the hair swap that exist already; only installed PES hair models are
offered, and only copies are written - the face and the donor are never changed."""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

from . import asset_catalog as catalog
from . import hair_swap

TUNE_DEFAULTS = dict(brightness=100, saturation=100, hue=0, contrast=100)      # per cent, hue in degrees
TUNE_LIMITS = dict(brightness=(50, 150), saturation=(0, 180), hue=(-180, 180), contrast=(60, 140))
SORTS = ('id', 'length', 'colour')
# position in mm, size in per cent, turns in degrees - the units and limits of the 3D page's hair sliders
MOVE_DEFAULTS = dict(dx=0, dy=0, dz=0, scale=100, turn_x=0, turn_y=0)
MOVE_LIMITS = dict(dx=(-5, 5), dy=(-5, 5), dz=(-5, 5), scale=(95, 105), turn_x=(-5, 5), turn_y=(-5, 5))
DEFAULT_STATE = dict(donor='', colour=None, beard=False, beard_colour=None, adjust=None, move=None)


def usable(record, own_id=''):
    return bool(record.get('compatible') and 'hair_high.fmdl' in record.get('models', []) and record.get('id') != own_id)


def styles(records, own_id='', query='', category='', colour='', preferences=None, favourites=False, sort='id'):
    """The donors to show, filtered and sorted."""
    preferences = preferences or {}
    rows = [r for r in records if usable(r, own_id) and catalog.matches(r, query, 'hair', category, colour, preferences)
            and (not favourites or preferences.get(r['key'], {}).get('favorite'))]
    number = lambda r: (not r['id'].isdecimal(), int(r['id']) if r['id'].isdecimal() else 0, r['id'])
    if sort == 'length':
        return sorted(rows, key=lambda r: ((r.get('hair_features') or {}).get('top', 0.0), number(r)))
    if sort == 'colour':
        return sorted(rows, key=lambda r: (sum(r.get('colour') or (999, 999, 999)), number(r)))
    return sorted(rows, key=number)


def _clean(values, defaults, limits):
    """Known keys inside their limits; None when nothing differs from the defaults."""
    out = dict(defaults)
    for key, (low, high) in limits.items():
        try:
            out[key] = int(round(min(high, max(low, float((values or {}).get(key, out[key]))))))
        except (TypeError, ValueError, AttributeError, OverflowError):
            pass
    return None if out == defaults else out


def clean_adjust(values):
    return _clean(values, TUNE_DEFAULTS, TUNE_LIMITS)


def clean_move(values):
    return _clean(values, MOVE_DEFAULTS, MOVE_LIMITS)


def move_hair(folder, values):
    """Move, scale and turn the hair and beard of the face COPY in `folder` (the roots stay on the skin)."""
    values = clean_move(values)
    if values is None:
        return 0
    from . import hair_transform
    from .model_viewer import Scene
    wish = hair_transform.Adjust(values['dx'] / 1000, values['dy'] / 1000, values['dz'] / 1000,
                                 values['scale'] / 100, values['turn_x'], values['turn_y'])
    scene = Scene(folder)
    scene.load_groups()
    face, changed = scene.head.face, set()
    for kind in ('hair', 'beard'):
        targets = []
        for group in (g for g in scene.groups if g.name == kind):
            mesh = face.model(group.model).meshes[group.source]
            index, weights = hair_transform.group_vertices(mesh.triangles, group.mask)
            if len(index):
                targets.append((mesh, index, weights, getattr(group, 'skin', None), group.model))
        if not targets:
            continue
        points = np.concatenate([mesh.positions().astype(float)[index] for mesh, index, *_ in targets])
        pivot = (points.min(0) + points.max(0)) / 2
        for mesh, index, weights, skin, model in targets:
            gap = hair_transform.skin_gap(mesh.positions().astype(float)[index], skin)
            if gap is not None:
                weights = hair_transform.reach_weights(weights, gap)
            _before, after, _info = hair_transform.apply_limited(mesh.vertices, index, weights, wish, pivot, skin, gap)
            for key, value in after.items():
                mesh.vertices[key] = value
            changed.add(model)
    if changed:
        for model in changed:
            face.fpk.set(model, face.model(model).to_bytes())
        face.write(str(Path(folder) / '#Win' / 'face.fpk'))
    return len(changed)


def tune(texture, adjust):
    """A float (H, W, 4) hair texture with brightness, saturation, hue and contrast changed; alpha is kept."""
    adjust = clean_adjust(adjust)
    if adjust is None:
        return texture
    out = np.array(texture, np.float32, copy=True)
    image = Image.fromarray(np.clip(out[..., :3] + 0.5, 0, 255).astype(np.uint8), 'RGB')
    if adjust['hue']:
        h, s, v = image.convert('HSV').split()
        shift = int(round(adjust['hue'] / 360.0 * 256))
        h = h.point([(i + shift) % 256 for i in range(256)])
        image = Image.merge('HSV', (h, s, v)).convert('RGB')
    if adjust['saturation'] != 100:
        image = ImageEnhance.Color(image).enhance(adjust['saturation'] / 100.0)
    rgb = np.asarray(image, np.float32)
    if adjust['contrast'] != 100:               # around the hair itself, not around the see-through background
        opaque = out[..., 3] > 128
        middle = np.median(rgb[opaque], axis=0) if opaque.any() else rgb.reshape(-1, 3).mean(0)
        rgb = middle + (rgb - middle) * (adjust['contrast'] / 100.0)
    out[..., :3] = np.clip(rgb * (adjust['brightness'] / 100.0), 0, 255)
    return out


def clean_state(state):
    out = dict(DEFAULT_STATE, **{k: v for k, v in (state or {}).items() if k in DEFAULT_STATE})
    out['adjust'] = clean_adjust(out['adjust'])
    out['move'] = clean_move(out['move'])
    return out


def build_copy(face_dir, donor_dir, destination, state, ref_uv=None):
    """Write the face with the chosen hair to `destination` (a new folder); returns (folder, notes)."""
    state = clean_state(state)
    notes = []
    folder = hair_swap.swap_hair(face_dir, donor_dir, destination, colour=state['colour'], keep_beard=state['beard'],
                                 ref_uv=ref_uv, adjust=state['adjust'],
                                 beard_colour=state['beard_colour'] if state['beard'] else None, notes=notes)
    move_hair(folder, state['move'])
    return folder, notes


def save_result(result, face_dir, destination):
    """Copy a previewed result to a new folder chosen by the user."""
    hair_swap.check_destination(face_dir, destination)
    destination = Path(destination)
    if destination.exists():
        destination.rmdir()                        # check_destination allows only an empty one
    shutil.copytree(result, destination)
    return destination


class History:
    """Undo / redo of the studio's choices."""

    def __init__(self, limit=50):
        self.items, self.index, self.limit = [dict(DEFAULT_STATE)], 0, limit

    def add(self, state):
        state = clean_state(state)
        if state == self.items[self.index]:
            return
        self.items = (self.items[:self.index + 1] + [state])[-self.limit:]
        self.index = len(self.items) - 1

    def step(self, offset):
        self.index = min(len(self.items) - 1, max(0, self.index + offset))
        return dict(self.items[self.index])
