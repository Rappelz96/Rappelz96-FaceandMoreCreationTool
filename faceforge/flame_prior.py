"""Use FLAME 2023 Open identity shapes to regularize the native PES fit.

FLAME 2023 Open: Max Planck Institute for Intelligent Systems, CC BY 4.0.
https://flame.is.tue.mpg.de/modellicense.html
Li et al., Learning a model of facial shape and expression from 4D scans, 2017.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

from .landmarks import detect, LEFT_EYE, RIGHT_EYE, LIPS_INNER
from .phototex import PhotoTextureError, umeyama
from .raster import rasterize

MODEL = Path(__file__).resolve().parents[1] / 'models' / 'flame2023_open.npz'
SKIN_VERTICES = 3931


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
    if not MODEL.is_file():
        raise PhotoTextureError('FLAME 2023 Open fehlt. Modell mit tools/import_flame.py importieren.')
    try:
        with np.load(MODEL, allow_pickle=False) as data:
            vertices = np.asarray(data['vertices'], np.float64)
            faces = np.asarray(data['faces'], np.intp)
            basis = np.asarray(data['shape'], np.float64)
    except (OSError, ValueError, KeyError) as ex:
        raise PhotoTextureError(f'FLAME-Modell kann nicht geladen werden: {ex}') from ex
    ids, triangles, weights = _embedding(vertices, faces)
    neutral = np.einsum('nk,nkc->nc', weights, vertices[triangles])
    modes = np.einsum('nk,nkcp->ncp', weights, basis[triangles])
    return ids, neutral, modes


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
