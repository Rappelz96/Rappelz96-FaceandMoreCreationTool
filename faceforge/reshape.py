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
import numpy as np

from .landmarks import detect, LEFT_EYE, RIGHT_EYE, LIPS_INNER, IRIS
from .phototex import head_landmarks, umeyama, rbf_fit, rbf_eval, PhotoTextureError

LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
SIDE_POINTS = [234, 454]              # face outline at the ears
CHIN = 152
TOP = 10


DEPTH_MIX = 0.6          # share of Depth Anything in the landmark depth (rest: MediaPipe)


def _fit(head, L, photo=None, P3=None, min_points=100):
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
        zd, r = landmark_depth(photo, L)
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


def _view_constraints(head, photo, L, P3, depth=0.5, strength=0.9, cap=0.025):
    """Return local 3D displacement constraints for one camera view."""
    P3, use, s, R, t, resid, rz = _fit(head, L, photo, P3)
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
                debug=None, use_flame=False):
    """The displacement field (callable: points (n,3) -> offsets (n,3), metres)."""
    photo = np.asarray(photo)[..., :3]
    L = detect(np.ascontiguousarray(photo, np.uint8))
    if L is None:
        raise PhotoTextureError('no face found in the photo')
    P3, use, s, R, t, resid, _ = _fit(head, L, photo)
    if debug is not None:
        debug['depth_model_r'] = _fit.depth_r
    # Front and oblique views contribute constraints to the same local-space
    # deformation field. Side views now guide geometry as well as texture.
    front_P, front_d, front_error, front_ids = _view_constraints(
        head, photo, L, P3, depth=depth, strength=strength, cap=cap)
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
    model = rbf_fit(X, Y, lam)
    if debug is not None:
        debug['rigid_error_px'] = front_error
        debug['side_views'] = side_metrics
        debug['max_move_mm'] = float(np.linalg.norm(front_d, axis=1).max() * 1000)
        debug['mean_move_mm'] = float(np.linalg.norm(front_d, axis=1).mean() * 1000)
    # the neck must meet the body exactly: fade the field out below the chin
    fade_top, fade_bottom = chin_y - 0.01, chin_y - 0.05

    def field(pts):
        pts = np.asarray(pts, np.float64)
        t = np.clip((pts[:, 1] - fade_bottom) / (fade_top - fade_bottom), 0, 1)
        return rbf_eval(model, pts) * (t * t * (3 - 2 * t))[:, None]
    return field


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


def reshape_to_photo(head, photo, side_photos=(), debug=None, passes=3, **kw):
    """Fit the head's shape to the photo in place, in a few passes (each one
    measures again on the reshaped head, so large differences are reached
    without one big, rough step).  Returns the field of the last pass."""
    first = None
    skin0 = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat']).copy()
    for k in range(passes):
        dk = {}
        field = shape_field(head, photo, side_photos=side_photos, debug=dk, **kw)
        if first is None:
            first = dk
        apply_field(head, field)
        if dk.get('rigid_error_px', 0) < 0.6:
            break
    if debug is not None:
        debug.update(first)
        skin1 = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
        debug['max_move_mm'] = float(np.linalg.norm(skin1 - skin0, axis=1).max() * 1000) \
            if skin1.shape == skin0.shape else first.get('max_move_mm', 0.0)
        debug['passes'] = k + 1
    if debug is not None:
        L = detect(np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8))
        _, use, _, _, _, resid, _ = _fit(head, L)
        debug['rigid_error_after_px'] = float(np.linalg.norm(resid[use], axis=1).mean())
    return field
