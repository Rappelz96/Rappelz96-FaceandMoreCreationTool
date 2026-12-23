"""Which existing head has the face shape of the photo?

All common PES heads share one UV layout.  The MediaPipe points are therefore located once on a reference head
(as UVs) and then read straight from the mesh of every other head: no rendering, a few milliseconds per head.
The proportions are cached in cache/head_geometry.npz."""
import json
import os

import numpy as np

from . import hairmatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'cache', 'head_geometry.npz')
VERSION = 1
UV_TOLERANCE = 0.012        # a landmark whose UV is further than this from every skin vertex is not there

# name, weight.  Widths are in face widths (234-454), heights in face heights (10-152).
FEATURES = (('height', 1.5), ('forehead', 0.8), ('cheekbones', 1.0), ('jaw', 1.5), ('jaw_low', 0.3),
            ('chin_width', 0.0), ('chin_height', 0.8), ('eye_distance', 1.0), ('eye_width', 0.5),
            ('eye_position', 0.4), ('nose_width', 1.0), ('nose_length', 0.8), ('mouth_width', 0.7),
            ('mouth_position', 0.7))


def features(points):
    """Proportions of 478 frontal points (N, 3); y may point up or down.  NaN where a point is missing."""
    p = np.asarray(points, np.float64)[:, :2]
    up = p[10] - p[152]
    height = float(np.linalg.norm(up))
    up = up / height
    across = lambda a, b: float(np.linalg.norm(p[a] - p[b]))
    width = across(234, 454)
    level = lambda i: float((p[i] - p[152]) @ up)          # height above the chin
    eye_r, eye_l = (p[33] + p[133]) / 2, (p[362] + p[263]) / 2
    eyes = float(((eye_r + eye_l) / 2 - p[152]) @ up)
    return np.array([height / width, across(54, 284) / width, across(116, 345) / width, across(172, 397) / width,
                     across(150, 379) / width, across(148, 377) / width, level(17) / height,
                     float(np.linalg.norm(eye_r - eye_l)) / width,
                     (across(33, 133) + across(362, 263)) / 2 / width, eyes / height,
                     across(98, 327) / width, (eyes - level(2)) / height, across(61, 291) / width,
                     level(0) / max(level(2), 1e-9)])


def frontal(photo_points, reference_points):
    """The photo's landmarks turned to face the front, by the rigid fit onto the reference head."""
    a, b = np.asarray(photo_points, np.float64).copy(), np.asarray(reference_points, np.float64)
    a[:, 1:] *= -1                                          # image: y down, z away  ->  model: y up, z front
    ok = ~np.isnan(b).any(1)[:len(a)]
    a0, b0 = a[ok] - a[ok].mean(0), b[:len(a)][ok] - b[:len(a)][ok].mean(0)
    u, _, vt = np.linalg.svd(a0.T @ b0)
    d = np.sign(np.linalg.det(u @ vt))
    return (a - a[ok].mean(0)) @ (u @ np.diag([1, 1, d]) @ vt)


def _skin(head):
    parts = [p for p in head.parts if p.material == hairmatch.SKIN]
    return np.concatenate([p.pos for p in parts]), np.concatenate([p.uv for p in parts])


def _nearest(uv, targets):
    """(index, distance) of the closest uv row for every target (NaN targets give inf)."""
    index, distance = np.zeros(len(targets), np.int64), np.full(len(targets), np.inf)
    for i, t in enumerate(targets):
        if not np.isnan(t).any():
            d = ((uv - t) ** 2).sum(1)
            index[i] = int(d.argmin())
            distance[i] = float(np.sqrt(d[index[i]]))
    return index, distance


def reference(ref_dir):
    """(uvs (478, 2), points (478, 3)) of the landmarks on the reference head."""
    from .head import Head
    from .phototex import head_landmarks
    head = Head(ref_dir)
    head.parts = [p for p in head.parts if not p.alpha_test]
    points, _ = head_landmarks(head, skin_snap=6)
    pos, uv = _skin(head)
    uvs = np.full((len(points), 2), np.nan)
    for i, point in enumerate(points):
        if not np.isnan(point).any():
            uvs[i] = uv[int(((pos - point) ** 2).sum(1).argmin())]
    return uvs, points


def head_features(face_dir, uvs):
    """Proportions of one head, None when it has another UV layout."""
    from .head import Head
    pos, uv = _skin(Head(face_dir))
    index, distance = _nearest(uv, uvs)
    points = pos[index]
    points[distance > UV_TOLERANCE] = np.nan
    f = features(points)
    return None if np.isnan(f).any() else f


def build(dirs, uvs, path=CACHE, progress=None):
    """{folder: proportions} of the folders, measured once and cached (None for heads that cannot be measured)."""
    known = {}
    try:
        with np.load(path, allow_pickle=False) as z:
            if int(z['version']) == VERSION:
                for d, k, f in zip(json.loads(str(z['dirs'])), z['keys'], z['features']):
                    known[d] = (float(k), None if np.isnan(f).any() else f)
    except (OSError, KeyError, ValueError):
        pass
    changed = False
    for n, d in enumerate(dirs):
        try:
            key = os.path.getmtime(os.path.join(d, '#Win', 'face.fpk'))
        except OSError:
            continue
        if d in known and known[d][0] == key:
            continue
        try:
            f = head_features(d, uvs)
        except Exception:                                   # noqa: BLE001 - a broken folder must not stop the rest
            f = None
        known[d] = (key, f)
        changed = True
        if progress and n % 100 == 0:
            progress(n, len(dirs))
        if n % 2000 == 1999:
            _save(path, known)
    if changed:
        _save(path, known)
    return {d: known[d][1] for d in dirs if d in known}


def _save(path, known):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    empty = np.full(len(FEATURES), np.nan)
    tmp = '%s.%d.tmp.npz' % (path, os.getpid())
    np.savez_compressed(tmp, version=VERSION, dirs=json.dumps(list(known)),
                        keys=np.array([k for k, _ in known.values()]),
                        features=np.array([empty if f is None else f for _, f in known.values()]))
    os.replace(tmp, path)


def distances(photo_features, population, expression=0.0):
    """{folder: shape distance}: weighted RMS of the differences in standard deviations of all heads."""
    dirs = [d for d, f in population.items() if f is not None]
    if not dirs:
        return {}
    matrix = np.array([population[d] for d in dirs])
    mean, std = matrix.mean(0), matrix.std(0) + 1e-6
    photo = np.clip((photo_features - mean) / std, -2.5, 2.5)
    weight = np.array([w for _, w in FEATURES])
    weight[[n for n, _ in FEATURES].index('mouth_width')] *= 1.0 - expression      # a smile widens the mouth
    d = np.sqrt((((matrix - mean) / std - photo) ** 2 * weight).sum(1) / weight.sum())
    return dict(zip(dirs, d.tolist()))
