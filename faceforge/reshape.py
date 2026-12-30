"""Step 3: fit the shape of an existing head to a photo.

The head's landmarks (3D points under MediaPipe's landmarks on its front
render) are compared with the photo's after the best similarity transform.
What is left over in the picture plane is how this face differs from the
head: wider cheeks, a longer nose, eyes further apart.  Those differences
become a smooth 3D displacement field (radial basis functions) that is pinned
to zero at the neck, the back and the top of the head, so the head still fits
the body and the hair.  The field moves every vertex of every model (skin,
eyes, eyelashes, hair, mouth), the face bones, the normals and tangents, and
the bounding boxes.

Expression in the photo is held back: the eyelids and lips only move as a
whole (a smile or squint does not close the eyes or stretch the mouth), and
the field is damped and capped.
"""
import os

import numpy as np

from .landmarks import detect, LEFT_EYE, RIGHT_EYE, LIPS_INNER, IRIS
from .phototex import head_landmarks, umeyama, rbf_fit, rbf_eval, PhotoTextureError

LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
SIDE_POINTS = [234, 454]              # face outline at the ears
CHIN = 152
TOP = 10


RESHAPE_VERSION = 5       # part of the fit cache key: 2 = expression damping and total-movement cap
DEPTH_MIX = 0.6          # share of Depth Anything in the landmark depth (rest: MediaPipe)

# Expression: a wide smile or an open mouth pulls cheeks, nose wings and the jaw line of the
# photo away from the neutral head.  Those landmarks are damped, so the head does not take over the grin.
JAW = [172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 58, 132, 93, 288, 361, 323]
CHEEKS = [50, 101, 118, 119, 205, 187, 123, 116, 280, 330, 347, 348, 425, 411, 352, 345, 36, 266]
NOSE_WINGS = [98, 327, 129, 358, 48, 278]
EXPRESSION_ZONE = JAW + CHEEKS + NOSE_WINGS
EXPRESSION_DAMPING = 0.75   # at full expression the zone keeps a quarter of its movement
MAX_TOTAL_MOVE = 0.045      # m: no face is pushed further than this from the donor head
MIN_PASS_CAP = 0.004
SMILE_WIDENING = 0.22     # a full smile makes the mouth about this much wider than at rest (measured on photos)
MOUTH_SCALE_LIMIT = 0.15  # the neutral mouth width may differ at most this much from the donor's


def expression_strength(L):
    """0 (neutral) .. 1 (broad smile or wide open mouth), from the photo's mouth landmarks."""
    width = np.linalg.norm(L[61, :2] - L[291, :2]) + 1e-6
    face = np.linalg.norm(L[234, :2] - L[454, :2]) + 1e-6
    gap = np.linalg.norm(L[13, :2] - L[14, :2]) / width                        # mouth open
    smile = width / face                                                        # mouth wide
    lift = ((L[13, 1] + L[14, 1]) / 2 - (L[61, 1] + L[291, 1]) / 2) / width      # corners up
    parts = (np.clip((gap - 0.06) / 0.14, 0, 1), np.clip((smile - 0.40) / 0.10, 0, 1),
             0.8 * np.clip((lift - 0.04) / 0.08, 0, 1))
    return float(max(parts))


def _fit(head, L, photo=None, P3=None, min_points=100, depth_at=None):
    """depth_at: where these landmarks are in `photo`, when L itself is an average of several photos."""
    if P3 is None:
        P3, _ = head_landmarks(head)
    use = ~np.isnan(P3[:, 0])
    use[IRIS] = False
    use[LIPS_INNER] = False
    if use.sum() < min_points:
        raise PhotoTextureError('too few landmarks on the head (%d)' % use.sum())
    Q = np.stack([L[:, 0], -L[:, 1], -L[:, 2]], 1)
    _fit.depth_r = None
    if photo is not None:
        from .depth import landmark_depth
        zd, r = landmark_depth(photo, L if depth_at is None else depth_at)
        _fit.depth_r = r
        if zd is not None:
            Q[:, 2] = (1 - DEPTH_MIX) * Q[:, 2] + DEPTH_MIX * zd
    s, R, t = umeyama(P3[use], Q[use])
    proj = s * P3 @ R.T + t
    resid = np.full((len(L), 2), np.nan)
    resid[use] = L[use, :2] - np.stack([proj[use, 0], -proj[use, 1]], 1)
    # depth (MediaPipe's estimate, same scale as x): how far nose, chin, brows
    # stand out compared with the head
    rz = np.full(len(L), np.nan)
    rz[use] = Q[use, 2] - proj[use, 2]
    rz[use] -= np.median(rz[use])
    _fit.depth = rz
    return P3, use, s, R, t, resid, rz


def _rotation_between(a, b):
    """Per-row rotation matrices turning unit vectors a into b."""
    v = np.cross(a, b)
    c = (a * b).sum(1)
    k = 1.0 / (1.0 + np.maximum(c, -0.999))
    vx = np.zeros((len(a), 3, 3))
    vx[:, 0, 1], vx[:, 0, 2] = -v[:, 2], v[:, 1]
    vx[:, 1, 0], vx[:, 1, 2] = v[:, 2], -v[:, 0]
    vx[:, 2, 0], vx[:, 2, 1] = -v[:, 1], v[:, 0]
    return np.eye(3)[None] + vx + vx @ vx * k[:, None, None]


def _vertex_normals(pos, tris):
    n = np.zeros_like(pos)
    a, b, c = pos[tris[:, 0]], pos[tris[:, 1]], pos[tris[:, 2]]
    fn = np.cross(c - a, b - a)                       # PES winds clockwise
    for k in range(3):
        np.add.at(n, tris[:, k], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def _view_constraints(head, photo, L, P3, depth=0.5, strength=0.9, cap=0.025, offsets=None, depth_at=None):
    """Return local 3D displacement constraints for one camera view."""
    P3, use, s, R, t, resid, rz = _fit(head, L, photo, P3, depth_at=depth_at)
    if offsets is not None:                  # the part of the difference that is only the facial expression
        ids, pixels = offsets
        resid[ids] -= pixels
    d = np.zeros((len(L), 3))
    cam = np.zeros((len(L), 3))
    cam[:, 0], cam[:, 1] = resid[:, 0] / s, -resid[:, 1] / s
    if depth:
        cam[:, 2] = np.where(np.isnan(rz), 0.0, rz) / s * depth
    d[use] = cam[use] @ R
    for group in (LEFT_EYE, RIGHT_EYE, LIPS_OUTER):
        g = [i for i in group if use[i]]
        if g:
            d[g] = d[g].mean(0)
    expression = expression_strength(L)
    zone = [i for i in EXPRESSION_ZONE if use[i]]
    if expression > 0 and zone:
        d[zone] *= 1.0 - EXPRESSION_DAMPING * expression
    d *= strength
    norm = np.linalg.norm(d, axis=1, keepdims=True)
    d *= np.minimum(1, cap / np.maximum(norm, 1e-12))
    return P3[use], d[use], float(np.linalg.norm(resid[use], axis=1).mean()), np.flatnonzero(use)


def _yaw(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


def _side_constraint(head, photo, strength, cap):
    """Fit one oblique photo against the visible side of the native PES head.

    Both yaw signs are tried because the image-landmark convention and PES
    local left/right convention differ between face packs. The better robust
    projection is retained.
    """
    from .sidephoto import check as check_side
    L, yaw = check_side(photo)
    best = None
    for angle in (-abs(yaw), abs(yaw)):
        P3, _ = head_landmarks(head, rotation=_yaw(angle))
        use = ~np.isnan(P3[:, 0])
        use[IRIS] = False
        use[LIPS_INNER] = False
        # eyes and mouth are shaped by the front photo (moved as whole groups
        # there); single side points on them pull eyelids and lips apart
        use[LEFT_EYE + RIGHT_EYE + LIPS_OUTER] = False
        if use.sum() < 45:
            continue
        try:
            _, u0, s, R, t, resid, _ = _fit(head, L, photo, P3, min_points=45)
        except (np.linalg.LinAlgError, ValueError):
            continue
        err = np.linalg.norm(resid[u0], axis=1)
        med = np.median(err)
        mad = np.median(np.abs(err - med)) * 1.4826 + 1e-6
        keep_local = err <= med + max(3.0, 2.5 * mad)
        ids = np.flatnonzero(u0)[keep_local]
        score = float(np.median(err[keep_local]))
        if best is None or score < best[0]:
            best = (score, P3, L, photo, ids, s, R, resid)
    if best is None:
        return None
    score, P3, L, photo, ids, s, R, resid = best
    # Only the side of the face (cheek, jaw, temple): what faces the front
    # camera is already fitted by the front photo, and a second, differing
    # target on the same points bends eyes, nose and mouth.
    skin = [p for p in head.parts if p.material == 'fox_skin_mat']
    if skin:
        spos = np.concatenate([p.pos for p in skin])
        snrm = np.concatenate([p.nrm for p in skin])
        near = np.argmin(((P3[ids][:, None, :] - spos[None]) ** 2).sum(-1), 1)
        nz = snrm[near, 2] / (np.linalg.norm(snrm[near], axis=1) + 1e-12)
        ids = ids[nz < 0.55]
        if len(ids) < 20:
            return None
    # Depth is useful for oblique views too, but only when the monocular model
    # agrees with MediaPipe's face-depth ordering.
    rz = np.zeros(len(L), np.float64)
    try:
        from .depth import landmark_depth
        zd, fit_r = landmark_depth(photo, L)
        if zd is not None and fit_r > 0.6:
            rz[ids] = zd[ids] - np.median(zd[ids])
    except Exception:  # noqa: BLE001 - a side fit still works without depth
        pass
    cam = np.zeros((len(L), 3), np.float64)
    cam[:, 0], cam[:, 1] = resid[:, 0] / s, -resid[:, 1] / s
    cam[:, 2] = rz / s * 0.35
    d = cam[ids] @ R * strength
    norm = np.linalg.norm(d, axis=1, keepdims=True)
    d *= np.minimum(1, cap / np.maximum(norm, 1e-12))
    return P3[ids], d, score, len(ids)


def shape_field(head, photo, side_photos=(), strength=0.9, cap=0.025, lam=0.002, depth=0.5,
                debug=None, use_flame=False, view=None):
    """The displacement field (callable: points (n,3) -> offsets (n,3), metres).
    view: from multi_photo.shape_view, when several front photos decide the shape."""
    own = None
    if view is not None:
        photo, own, L = view
    photo = np.asarray(photo)[..., :3]
    if view is None:
        L = detect(np.ascontiguousarray(photo, np.uint8))
    if L is None:
        raise PhotoTextureError('no face found in the photo')
    P3, use, s, R, t, resid, _ = _fit(head, L, photo, depth_at=own)
    if debug is not None:
        debug['depth_model_r'] = _fit.depth_r
        debug['expression'] = round(expression_strength(L), 2)
    # Front and oblique views contribute constraints to the same local-space
    # deformation field. Side views now guide geometry as well as texture.
    offsets = None
    if use_flame:
        from .flame_prior import MIN_EXPRESSION, expression_offsets
        if expression_strength(L) > MIN_EXPRESSION:
            offsets = expression_offsets(L)
        if debug is not None:
            debug['flame_expression'] = offsets is not None
    front_P, front_d, front_error, front_ids = _view_constraints(
        head, photo, L, P3, depth=depth, strength=strength, cap=cap, offsets=offsets, depth_at=own)
    if use_flame:
        from .flame_prior import regularize
        front_d, count = regularize(front_P, front_d, front_ids)
        norm = np.linalg.norm(front_d, axis=1, keepdims=True)
        front_d *= np.minimum(1, cap / np.maximum(norm, 1e-12))
        if debug is not None:
            debug['flame_landmarks'] = count
    points, moves = [front_P], [front_d]
    side_metrics = []
    for side in side_photos or ():
        try:
            c = _side_constraint(head, side, strength, cap)
            if c is not None:
                sp, sd, se, sn = c
                points.append(sp); moves.append(sd)
                side_metrics.append({'error_px': se, 'points': sn})
        except (ValueError, RuntimeError, np.linalg.LinAlgError):
            continue

    # expression: the head's own closed mouth is the reference; its lips and corners stay where they are
    pin = np.zeros((0, 3))
    if expression_strength(L) > 0.3:
        ids = [i for i in LIPS_OUTER + list(LIPS_INNER) + [61, 291, 0, 17, 13, 14] if use[i] or not np.isnan(P3[i, 0])]
        pin = P3[sorted(set(ids))]
        pin = pin[~np.isnan(pin[:, 0])]
        points.append(pin); moves.append(np.zeros_like(pin))
    # anchors with no movement: neck, back and top of the head
    skin = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
    side_depth = P3[SIDE_POINTS, 2]
    side_depth = side_depth[np.isfinite(side_depth)]
    # A frontal-only landmark pass can leave every side landmark undefined.
    # Use the model's median depth for the rear-head anchors in that case.
    side_z = float(np.median(side_depth)) if len(side_depth) else float(np.median(skin[:, 2]))
    chin_y = P3[CHIN, 1] if use[CHIN] else np.nanmin(P3[:, 1])
    top_y = skin[:, 1].max()
    rng = np.random.default_rng(0)
    anchors = []
    for sel in (skin[:, 1] < chin_y - 0.035, skin[:, 2] < side_z - 0.03, skin[:, 1] > top_y - 0.025):
        pts = skin[sel]
        if len(pts):
            anchors.append(pts[rng.choice(len(pts), min(80, len(pts)), replace=False)])
    A = np.concatenate(anchors)
    X = np.concatenate([*points, A])
    Y = np.concatenate([*moves, np.zeros_like(A)])
    X, Y = _shape_model_constraints(head, points, moves, X, Y, A, debug)
    model = rbf_fit(X, Y, lam)
    if debug is not None:
        debug['rigid_error_px'] = front_error
        debug['side_views'] = side_metrics
        debug['max_move_mm'] = float(np.linalg.norm(front_d, axis=1).max() * 1000)
        debug['mean_move_mm'] = float(np.linalg.norm(front_d, axis=1).mean() * 1000)
    # the neck must meet the body exactly: fade the field out below the chin
    fade_top, fade_bottom = chin_y - 0.01, chin_y - 0.05

    # expression: around the mouth the head keeps its own closed shape (smooth fade back to the field)
    mouth_hold = None
    expression = expression_strength(L)
    if expression > 0.3 and use[61] and use[291]:
        lips = P3[[i for i in LIPS_OUTER if not np.isnan(P3[i, 0])]]
        centre, width = lips.mean(0), float(np.linalg.norm(P3[61] - P3[291]))
        mouth_hold = (centre, width, min(1.0, expression * 1.3))
        # the smile widens the mouth in the photo: take over the width the mouth has at rest (photo width taken back by the
        # smile) instead of keeping the donor's, so the mouth still fits the person
        photo_ratio = np.linalg.norm(L[61, :2] - L[291, :2]) / (np.linalg.norm(L[234, :2] - L[454, :2]) + 1e-6)
        donor_ratio = width / (float(np.linalg.norm(P3[234] - P3[454])) + 1e-9) if not np.isnan(P3[[234, 454]]).any() else 0
        if donor_ratio > 0:
            scale = photo_ratio / (1 + SMILE_WIDENING * expression) / donor_ratio
            mouth_scale = float(np.clip(scale, 1 - MOUTH_SCALE_LIMIT, 1 + MOUTH_SCALE_LIMIT)) - 1
            mouth_hold = mouth_hold + (mouth_scale,)

    def field(pts):
        pts = np.asarray(pts, np.float64)
        t = np.clip((pts[:, 1] - fade_bottom) / (fade_top - fade_bottom), 0, 1)
        out = rbf_eval(model, pts) * (t * t * (3 - 2 * t))[:, None]
        if mouth_hold is not None:
            centre, width, amount = mouth_hold[:3]
            d = np.linalg.norm((pts - centre) * np.array([1.0, 1.6, 0.8]), axis=1) / width
            u = np.clip((d - 0.6) / 0.9, 0, 1)
            inside = 1 - u * u * (3 - 2 * u)
            out = out * (1 - amount * inside)[:, None]
            if len(mouth_hold) > 3:                                    # neutral mouth width: stretch sideways round the mouth
                out = out.copy()
                out[:, 0] += mouth_hold[3] * (pts[:, 0] - centre[0]) * inside
        return out
    return field


SHAPE_MODEL_MODE = os.environ.get('FACEFORGE_SHAPE', '')      # '' (off), 'mix' or 'pca'  (experiment)
SHAPE_MODEL_PRIOR = float(os.environ.get('FACEFORGE_SHAPE_PRIOR', '0.2'))
SHAPE_MODEL_EXTRA = 400


def _shape_model_constraints(head, points, moves, X, Y, anchors, debug=None):
    """Optional: the landmark moves are replaced/blended by what the head-shape model (PCA of real heads) makes of
    them, and the model's move at more points of the face is added, so the whole head follows as real heads do."""
    if not SHAPE_MODEL_MODE:
        return X, Y
    from . import shape_model
    model = shape_model.load()
    part = shape_model.face_part(head)
    if model is None or part is None:
        return X, Y
    idx = shape_model.reorder(part, model.uv)
    if idx is None:
        return X, Y
    base = np.asarray(part.pos, np.float64)[idx]
    P = np.concatenate(points[:1]); D = np.concatenate(moves[:1])
    nearest = np.linalg.norm(P[:, None, :] - base[None, :, :], axis=2)
    ids = nearest.argmin(1)
    keep = nearest.min(1) < 0.012                         # constraint points that sit on the face mesh
    if keep.sum() < 20:
        return X, Y
    dc = model.fit_delta(base, ids[keep], P[keep] + D[keep], prior=SHAPE_MODEL_PRIOR)
    shape_delta = model.delta(dc)
    rng = np.random.default_rng(1)
    extra = rng.choice(len(base), SHAPE_MODEL_EXTRA, replace=False)
    n_front = len(P)
    rest = X[n_front:-len(anchors)] if len(anchors) else X[n_front:]
    rest_y = Y[n_front:-len(anchors)] if len(anchors) else Y[n_front:]
    if SHAPE_MODEL_MODE == 'pca':
        front_move = shape_delta[ids]
    else:
        front_move = 0.5 * (D + shape_delta[ids])
    if debug is not None:
        debug['shape_model_heads'] = model.count
        debug['shape_model_move_mm'] = float(np.linalg.norm(shape_delta, axis=1).mean() * 1000)
    return (np.concatenate([P, base[extra], rest, anchors]),
            np.concatenate([front_move, shape_delta[extra], rest_y, np.zeros_like(anchors)]))


EYE_FULL, EYE_NONE = 0.022, 0.045    # m from an eye's centre: moved evenly up to here, freely from there on
EYE_HALF = 0.0305                    # m from the middle to an eye: typical for the game's own faces (measured on 190)
EYE_APART = 0.5                      # share of a different eye distance that is taken over


def calm_eyes(field, centres):
    """The field with the eyes left on both sides at the same place.  The game draws the eyeballs itself; lids that
    follow a slightly turned head in the photo make the player look cross-eyed."""
    if len(centres) < 2:
        return field
    eyes = np.array([centres['right'], centres['left']], np.float64)
    mirror = np.array([-1.0, 1.0, 1.0])

    def even(points):
        return (field(points) + field(points * mirror) * mirror) / 2

    there = eyes + even(eyes)                                   # where the two eye openings would end up
    half = EYE_HALF + EYE_APART * ((there[1, 0] - there[0, 0]) / 2 - EYE_HALF)
    height, depth = there[:, 1].mean(), there[:, 2].mean()
    wanted = np.array([[-half, height, depth], [half, height, depth]])

    def calmed(points):
        move = field(points)
        distance = np.linalg.norm(points[:, None] - eyes[None], axis=2)
        t = np.clip((EYE_NONE - distance) / (EYE_NONE - EYE_FULL), 0.0, 1.0)
        weight = t * t * (3 - 2 * t)
        move = move + weight.max(1)[:, None] * (even(points) - move)
        # each eye region as a whole to its place; where both reach, they share
        return move + (weight / np.maximum(weight.sum(1), 1.0)[:, None]) @ (wanted - there)

    return calmed


def apply_field(head, field):
    """Move every vertex, face bone, normal and tangent of all models of the head."""
    for mname in head.face.model_names():
        m = head.face.model(mname)
        for i, mesh in enumerate(m.meshes):
            old = mesh.positions().astype(np.float64)
            new = old + field(old)
            if 'eye' in m.material_of(i)['name'].lower() and 'line' not in m.material_of(i)['name'].lower() \
                    and 'lash' not in m.material_of(i)['name'].lower() and 'occlusion' not in m.material_of(i)['name'].lower():
                new = old + (new - old).mean(0)            # eyeballs: shift, never squash
            tris = mesh.triangles.astype(np.int64)
            n0, n1 = _vertex_normals(old, tris), _vertex_normals(new, tris)
            rot = _rotation_between(n0, n1)
            for key in ('normal', 'tangent'):
                if key in mesh.vertices:
                    v = mesh.vertices[key].astype(np.float64)
                    xyz = np.einsum('nij,nj->ni', rot, v[:, :3])
                    xyz /= np.linalg.norm(xyz, axis=1, keepdims=True) + 1e-12
                    v[:, :3] = xyz
                    mesh.vertices[key] = v.astype(mesh.vertices[key].dtype)
            mesh.set_positions(new)
        for b in m.bones:
            if m.strings[b.name].startswith('skf_'):
                p = np.array(b.world_position[:3], np.float64)
                q = p + field(p[None])[0]
                b.world_position = (float(q[0]), float(q[1]), float(q[2]), b.world_position[3])
        m.update_bounds()
    head.refresh()


def reshape_to_photo(head, photo, side_photos=(), debug=None, passes=3, front_photos=(), **kw):
    """Fit the head's shape to the photo in place, in a few passes (each one
    measures again on the reshaped head, so large differences are reached
    without one big, rough step).  Returns the field of the last pass."""
    from .eyeballs import lid_centres
    first, view, seen = None, None, {}
    if len(front_photos):                    # other front photos of the same player help with the shape
        from .multi_photo import shape_view
        view = shape_view(photo, front_photos, seen)
    if view is not None:
        kw['view'] = view
    skin0 = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat']).copy()
    base_cap = kw.pop('cap', 0.025)
    for k in range(passes):
        dk = {}
        # every pass may move less, the further the head already is from the donor: a plausible face
        now = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
        moved = float(np.linalg.norm(now - skin0, axis=1).max()) if now.shape == skin0.shape else 0.0
        cap = float(np.clip(MAX_TOTAL_MOVE - moved, MIN_PASS_CAP, base_cap))
        field = shape_field(head, photo, side_photos=side_photos, debug=dk, cap=cap, **kw)
        if first is None:
            first = dk
        field = calm_eyes(field, lid_centres(head))
        apply_field(head, field)
        if dk.get('rigid_error_px', 0) < 0.6:
            break
    if debug is not None:
        debug.update(first)
        debug.update(seen)
        skin1 = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
        debug['max_move_mm'] = float(np.linalg.norm(skin1 - skin0, axis=1).max() * 1000) \
            if skin1.shape == skin0.shape else first.get('max_move_mm', 0.0)
        debug['passes'] = k + 1
    if debug is not None:
        L = view[2] if view is not None else detect(np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8))
        _, use, _, _, _, resid, _ = _fit(head, L)
        debug['rigid_error_after_px'] = float(np.linalg.norm(resid[use], axis=1).mean())
    return field
