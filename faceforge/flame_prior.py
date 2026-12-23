"""Use FLAME 2023 Open identity shapes to regularize the native PES fit.

FLAME 2023 Open: Max Planck Institute for Intelligent Systems, CC BY 4.0.
https://flame.is.tue.mpg.de/modellicense.html
Li et al., Learning a model of facial shape and expression from 4D scans, 2017.
"""
import base64
import hashlib
import json
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np

from .landmarks import detect, LEFT_EYE, RIGHT_EYE, LIPS_INNER
from .phototex import PhotoTextureError, umeyama
from .raster import rasterize

MODEL = Path(__file__).resolve().parents[1] / 'models' / 'flame2023_open.npz'
SKIN_VERTICES = 3931
# the expression modes come with the program (updates cannot write into models/)
EXPRESSION = Path(__file__).resolve().parent / 'flame_expression.json'
MIN_EXPRESSION = 0.05      # reshape.expression_strength below this counts as a neutral photo


def _embedding(vertices, faces):
    """Find MediaPipe landmarks on a shaded render of the neutral mesh."""
    from .reshape import _vertex_normals

    size = 768
    skin = vertices[:SKIN_VERTICES]
    lo, hi = skin.min(axis=0), skin.max(axis=0)
    span = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.12
    if span <= 0:
        raise PhotoTextureError('FLAME: neutral mesh has no extent')
    xy = ((vertices[:, :2] - (lo[:2] + hi[:2]) / 2)
          * [size / span, -size / span] + size / 2)
    ids, bary, _ = rasterize(xy[faces], size, size, depth=-vertices[faces, 2])
    shown = ids >= 0
    hit = faces[ids[shown]]
    normals = _vertex_normals(vertices, faces)
    # Face visibility determines which winding points towards the camera.
    n = np.einsum('nk,nkd->nd', bary[shown], normals[hit])
    if np.median(n[:, 2]) < 0:
        n = -n
    light = np.clip(0.55 + n @ [0.14, 0.21, 0.43], 0.30, 1.0)
    colour = np.broadcast_to([219, 174, 151], (len(hit), 3)).copy()
    eyeballs = (hit >= SKIN_VERTICES).all(axis=1)
    colour[eyeballs] = [228, 223, 216]
    rows, cols = np.nonzero(shown)
    front_eyes = xy[SKIN_VERTICES:]
    for sign in (-1, 1):
        half = front_eyes[(front_eyes[:, 0] - size / 2) * sign > 0]
        if len(half):
            centre = half.mean(axis=0)
            iris = eyeballs & (np.hypot(cols - centre[0], rows - centre[1]) < size * 0.020)
            colour[iris] = [74, 62, 53]
    render = np.full((size, size, 3), 140, np.uint8)
    render[shown] = (colour * light[:, None]).astype(np.uint8)

    landmarks = detect(render)
    if landmarks is None:
        raise PhotoTextureError('FLAME: no landmarks found on the neutral mesh')
    x, y = np.clip(np.rint(landmarks[:468, :2]).astype(int), 0, size - 1).T
    triangles = ids[y, x]
    valid = triangles >= 0
    valid[LEFT_EYE + RIGHT_EYE + LIPS_INNER] = False
    valid &= (faces[np.maximum(triangles, 0)] < SKIN_VERTICES).all(axis=1)
    if np.count_nonzero(valid) < 100:
        raise PhotoTextureError('FLAME: too few skin landmarks on the neutral mesh')
    ids = np.flatnonzero(valid)
    return ids, faces[triangles[valid]], bary[y[valid], x[valid]]


@lru_cache(maxsize=1)
def load_prior():
    return _load()[:3]


@lru_cache(maxsize=1)
def _load():
    """ids, neutral points, identity modes and (None for an older import) expression modes."""
    if not MODEL.is_file():
        raise PhotoTextureError('FLAME 2023 Open fehlt. Modell mit tools/import_flame.py importieren.')
    try:
        with np.load(MODEL, allow_pickle=False) as data:
            vertices = np.asarray(data['vertices'], np.float64)
            faces = np.asarray(data['faces'], np.intp)
            basis = np.asarray(data['shape'], np.float64)
            expression = np.asarray(data['expression'], np.float64) if 'expression' in data.files else None
    except (OSError, ValueError, KeyError) as ex:
        raise PhotoTextureError(f'FLAME-Modell kann nicht geladen werden: {ex}') from ex
    if expression is None:
        expression = shipped_expression(vertices)
    ids, triangles, weights = _embedding(vertices, faces)
    neutral = np.einsum('nk,nkc->nc', weights, vertices[triangles])
    modes = np.einsum('nk,nkcp->ncp', weights, basis[triangles])
    if expression is not None:
        expression = np.einsum('nk,nkcp->ncp', weights, expression[triangles])
    return ids, neutral, modes, expression


def shipped_expression(vertices):
    """(n vertices, 3, modes) expression shapes for this FLAME mesh from the program's data file, or None."""
    try:
        doc = json.loads(EXPRESSION.read_text('utf-8'))
        if doc['mesh'] != hashlib.sha256(np.asarray(vertices, '<f4').tobytes()).hexdigest():
            return None
        values = np.frombuffer(zlib.decompress(base64.b64decode(doc['data'])), '<f2').reshape(doc['shape'])
    except (OSError, ValueError, KeyError, TypeError, zlib.error):
        return None
    out = np.zeros((len(vertices), *values.shape[1:]))
    out[:len(values)] = values                  # skin vertices; the eyeballs do not move
    return out


def has_expression():
    return MODEL.is_file() and _load()[3] is not None


def expression_offsets(landmarks):
    """How far a smile or open mouth moves the photo landmarks, as (ids, (n, 2) pixel offsets: x right, y down).

    Identity and expression are fitted together to the front view; only the expression part is returned.
    None without expression modes or when the landmarks do not fit the model."""
    ids, neutral, identity, expression = _load()
    if expression is None:
        return None
    observed = np.stack([landmarks[ids, 0], -landmarks[ids, 1], -landmarks[ids, 2]], 1)
    scale, rotation, shift = umeyama(observed, neutral)
    if not np.isfinite(scale) or scale <= 0:
        return None
    target = scale * observed @ rotation.T + shift
    modes = np.concatenate([identity, expression], axis=2)
    penalty = np.diag(np.r_[np.full(identity.shape[2], 0.0025**2), np.full(expression.shape[2], 0.006**2)])
    shape, values = neutral, np.zeros(modes.shape[2])
    for _ in range(3):
        s, r, t = umeyama(shape, target)
        aligned = s * shape @ r.T + t
        field = s * np.einsum('ij,njp->nip', r, modes)
        field -= field.mean(axis=0, keepdims=True)
        xy = field[:, :2].reshape(-1, modes.shape[2])
        rest = (target - (aligned + field @ values))[:, :2].reshape(-1)
        values = np.clip(values + np.linalg.solve(xy.T @ xy + penalty, xy.T @ rest - penalty @ values), -3, 3)
        shape = neutral + modes @ values
    if np.median(np.linalg.norm((target - aligned - field @ values)[:, :2], axis=1)) > 0.025:
        return None
    offset = field[..., identity.shape[2]:] @ values[identity.shape[2]:]
    offset[:, 2] = 0.0
    pixels = offset @ rotation / scale                 # back into the photo's frame
    return ids, np.stack([pixels[:, 0], -pixels[:, 1]], 1)


def regularize(points, moves, landmark_ids):
    """Blend identity-space XY motion into the front constraints. Keep native depth."""
    ids, neutral, modes = load_prior()
    _, native_rows, flame_rows = np.intersect1d(landmark_ids, ids, return_indices=True)
    if len(native_rows) < 90:
        return moves, 0
    source = neutral[flame_rows]
    target = points[native_rows]
    scale, rotation, shift = umeyama(source, target)
    aligned = scale * source @ rotation.T + shift
    if not np.isfinite(scale) or np.median(np.linalg.norm(aligned - target, axis=1)) > 0.025:
        return moves, 0
    field = scale * np.einsum('ij,njp->nip', rotation, modes[flame_rows])
    # Translation already belongs to the camera fit, so center the modes.
    field -= field.mean(axis=0, keepdims=True)
    xy = field[:, :2].reshape(-1, field.shape[-1])
    target_xy = moves[native_rows, :2].reshape(-1)
    coefficients = np.linalg.solve(xy.T @ xy + np.eye(xy.shape[1]) * 0.0025**2, xy.T @ target_xy)
    fitted = (xy @ np.clip(coefficients, -3, 3)).reshape(-1, 2)
    result = moves.copy()
    result[native_rows, :2] = 0.65 * moves[native_rows, :2] + 0.35 * fitted
    return result, len(native_rows)
