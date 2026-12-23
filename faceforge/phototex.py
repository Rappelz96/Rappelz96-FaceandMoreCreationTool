"""Step 2: put a photo onto the texture of an existing head.

1. The head is rendered from the front with its own texture and MediaPipe
   finds the 478 face landmarks on that picture; each becomes a 3D point on
   the head surface.
2. The same landmarks are found in the photo.  A similarity transform
   (rotation, scale, shift) puts the head into the photo's camera, a smooth
   radial-basis warp moves the head's landmarks onto the photo's ones.
3. Every texel of face_bsm_alp is followed through the UV map to its point
   on the head and from there into the photo.  Texels the photo does not
   show (turned away, hidden, outside the face, inside an open mouth) keep
   the head's own texture, whose skin tone is first matched to the photo.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .landmarks import detect, FACE_OVAL, LIPS_INNER, IRIS, LEFT_EYE, RIGHT_EYE
from .raster import rasterize, interpolate, sample

SKIN_TEXTURE = 'face_bsm_alp'
SKIN_MATERIALS = ('fox_skin_mat',)
# surfaces of the face itself (no hair, no scalp shell): landmarks and occlusion
FACE_MATERIALS = ('fox_skin_mat', 'eyeline_sg')


def face_parts(head):
    return [k for k, p in enumerate(head.parts) if p.material.lower() in FACE_MATERIALS]


class PhotoTextureError(RuntimeError):
    pass


LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]


# ------------------------------------------------------------------ helpers
def push_pull(img, weight, work=256):
    """Fill an image everywhere from the pixels with weight > 0 (smoothly,
    like a pyramid in-painting).  img (H, W, C), weight (H, W) -> (H, W, C)."""
    H, W = weight.shape

    def down(a):
        h, w = a.shape[:2]
        a = a[:h // 2 * 2, :w // 2 * 2]
        return a.reshape(h // 2, 2, w // 2, 2, *a.shape[2:]).mean((1, 3))
    # work on a small grid: the tone field is smooth anyway
    sy, sx = max(1, H // work), max(1, W // work)
    wt = weight[:H // sy * sy, :W // sx * sx].reshape(H // sy, sy, W // sx, sx).mean((1, 3))
    cw = (img * weight[..., None])[:H // sy * sy, :W // sx * sx].reshape(H // sy, sy, W // sx, sx, -1).mean((1, 3))
    levels = [(cw, wt)]
    while min(levels[-1][1].shape) > 1:
        levels.append((down(levels[-1][0]), down(levels[-1][1])))
    res = None
    for cw_l, w_l in reversed(levels):
        avg = cw_l / np.maximum(w_l, 1e-6)[..., None]
        if res is None:
            res = avg
            continue
        up = _resize(res, w_l.shape[1], w_l.shape[0])       # bilinear, no blocks
        a = np.clip(w_l * 4, 0, 1)[..., None]
        res = a * avg + (1 - a) * up
    for _ in range(3):                                      # soften: three 5-tap box passes
        for ax in (0, 1):
            p = np.pad(res, [(2, 2) if a == ax else (0, 0) for a in range(3)], mode='edge')
            res = sum(np.take(p, range(i, i + res.shape[ax]), axis=ax) for i in range(5)) / 5
    return _resize(res, W, H)


def _resize(a, w, h):
    return np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.BILINEAR))
                     for k in range(a.shape[-1])], -1)


def photo_hair_mask(photo, pw, below=None):
    """Hair in the photo (MediaPipe segmenter), grown a little and softened:
    strands of a fringe must not land on the forehead.  Only above the image
    row `below` (the brows): further down "hair" is the beard, which belongs
    on the texture.  All zero when the segmenter model is not installed."""
    try:
        from .hairmatch import _segment, HAIR_CLASS
        seg = _segment(photo)
    except FileNotFoundError:
        return np.zeros(photo.shape[:2], np.float32)
    hair = seg == HAIR_CLASS
    if below is not None:
        hair[int(max(0, below)):] = False
    m = Image.fromarray((hair * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(max(3, pw // 90) | 1)).filter(ImageFilter.GaussianBlur(max(2, pw // 110)))
    return np.asarray(m, np.float32) / 255.0


def soften_features(tex, weight, fine=1.5, coarse=18.0, channels=(0, 1)):
    """Remove the wrinkle-sized features (brow ridges, beard bumps, painted
    brows) from a map where weight is 1, keep the fine grain (pores) and the
    broad shape.  tex (H, W, 4) uint8/float, weight (h, w) 0..1 at any size."""
    out = np.array(tex, np.float32, copy=True)
    H, W = out.shape[:2]
    wgt = np.asarray(Image.fromarray(np.clip(weight * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
                     np.float32) / 255.0
    for k in channels:
        ch = Image.fromarray(np.clip(out[..., k], 0, 255).astype(np.uint8))
        f = np.asarray(ch.filter(ImageFilter.GaussianBlur(fine * W / 1024)), np.float32)
        c = np.asarray(ch.filter(ImageFilter.GaussianBlur(coarse * W / 1024)), np.float32)
        new = c + (out[..., k] - f)
        out[..., k] = out[..., k] * (1 - wgt) + new * wgt
    return np.clip(out, 0, 255)


def umeyama(src, dst):
    """Similarity (s, R, t) with dst ~ s R src + t (least squares)."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, S, Vt = np.linalg.svd(b.T @ a / len(src))
    D = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        D[2, 2] = -1
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / (a ** 2).sum(1).mean()
    return s, R, md - s * R @ ms


def rbf_fit(X, Y, lam):
    """Polyharmonic (phi = r) interpolation X (k,3) -> Y (k,c) with smoothing lam."""
    k = len(X)
    # phi = r is conditionally negative definite: smoothing enters with a minus
    K = np.linalg.norm(X[:, None] - X[None], axis=2) - np.diag(np.broadcast_to(np.asarray(lam, float), (k,)))
    P = np.hstack([np.ones((k, 1)), X])
    A = np.zeros((k + 4, k + 4))
    A[:k, :k], A[:k, k:], A[k:, :k] = K, P, P.T
    sol = np.linalg.solve(A, np.vstack([Y, np.zeros((4, Y.shape[1]))]))
    return X, sol[:k], sol[k:]


def rbf_eval(model, Z):
    X, w, a = model
    out = np.hstack([np.ones((len(Z), 1)), Z]) @ a
    for i in range(0, len(Z), 4096):
        out[i:i + 4096] += np.linalg.norm(Z[i:i + 4096, None] - X[None], axis=2) @ w
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def polygon_mask(shape, pts, grow=0.0, blur=0.0):
    """Filled polygon mask (float 0..1) of an image shape, optionally grown
    (> 0) or shrunk (< 0) by a factor of its size around its centre, blurred."""
    pts = np.asarray(pts, float)
    c = pts.mean(0)
    pts = c + (pts - c) * (1 + grow)
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255.0


CHEEK_POINTS = [50, 280, 101, 330, 118, 347, 205, 425, 151, 9]   # cheeks and middle forehead
BROW_POINTS = [70, 63, 105, 66, 107, 336, 296, 334, 293, 300]


def _ycbcr(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return np.stack([y, 0.564 * (b - y), 0.713 * (r - y)], -1)


def forehead_skin_mask(photo, L):
    """1 where the photo shows skin, judged by colour above the eyebrows
    (hair falling onto the forehead drops to 0); 1 everywhere below them."""
    ph, pw = photo.shape[:2]
    img = _ycbcr(photo.astype(np.float32))
    rad = max(2, int(0.02 * pw))
    samples = []
    for i in CHEEK_POINTS:
        x, y = int(L[i, 0]), int(L[i, 1])
        samples.append(img[max(0, y - rad):y + rad, max(0, x - rad):x + rad].reshape(-1, 3))
    s = np.concatenate(samples)
    mu = np.median(s, 0)
    spread = np.maximum(np.percentile(np.abs(s - mu), 90, axis=0), (12.0, 4.0, 4.0))
    d = np.abs(img - mu) / spread
    # brightness may vary more than colour (shading), hair differs in both
    dist = np.sqrt((0.5 * d[..., 0]) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)
    skin = 1 - smoothstep(1.2, 2.2, dist)
    skin = np.asarray(Image.fromarray((skin * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
                      .filter(ImageFilter.GaussianBlur(0.01 * pw)), np.float32) / 255
    brow_y = L[BROW_POINTS, 1].mean()
    below = smoothstep(brow_y - 0.03 * pw, brow_y + 0.01 * pw, np.arange(ph, dtype=np.float32))[:, None]
    return np.maximum(skin, below)


# ------------------------------------------------------------------ main
def head_landmarks(head, size=768, rotation=None, skin_snap=0):
    """3D points on the head under the MediaPipe landmarks of its front render.
    Returns (points (478,3) with NaN where a landmark misses the skin, render)."""
    # Render from the requested camera angle when fitting side references.
    # The returned points stay in the model's local coordinate system: the
    # renderer uses the rotation only for projection and visibility.
    r = head.render(size, rotation=rotation)
    lm = detect(r['image'])
    if lm is None:
        raise PhotoTextureError('no face found on the rendered head')
    skin = set(face_parts(head))
    pts = np.full((len(lm), 3), np.nan)
    if skin_snap:
        triangles = r['tri_id']
        on_skin = (triangles >= 0) & np.isin(r['owner'][np.maximum(triangles, 0)], list(skin))
    for i, (x, y, _) in enumerate(lm):
        xi, yi = int(np.clip(x, 0, size - 1)), int(np.clip(y, 0, size - 1))
        t = r['tri_id'][yi, xi]
        if t < 0 or r['owner'][t] not in skin:
            if not skin_snap:
                continue
            x0, y0 = max(0, xi - skin_snap), max(0, yi - skin_snap)
            xs_max, ys_max = xi + skin_snap + 1, yi + skin_snap + 1
            ys, xs = np.nonzero(on_skin[y0:ys_max, x0:xs_max])
            if not len(xs):
                continue
            distance = (xs + x0 - x) ** 2 + (ys + y0 - y) ** 2
            nearest = int(distance.argmin())
            if distance[nearest] > skin_snap ** 2:
                continue
            xi, yi = xs[nearest] + x0, ys[nearest] + y0
            t = triangles[yi, xi]
        f = r['faces'][t]
        pts[i] = (r['pos'][f] * r['bary'][yi, xi][:, None]).sum(0)
    return pts, r


MOUTH_OPEN = 0.08         # inner lip gap / mouth width above this: mouth open (teeth)
SHARP = [33, 133, 263, 362, 61, 291, 1, 4, 98, 327, 0, 17, 13, 14, 152]   # eye and mouth corners, nose, chin


def mouth_gap(L):
    """Inner lip gap (landmarks 13/14) in mouth widths (61/291)."""
    return float(np.linalg.norm(L[13, :2] - L[14, :2]) / (np.linalg.norm(L[61, :2] - L[291, :2]) + 1e-6))


def close_mouth(photo, L):
    """An open mouth (teeth, tongue) in the photo: the inner mouth is filled
    with the lips' own colour, so no teeth are painted on the closed mouth
    of the PES head.  Returns (photo, filled)."""
    if mouth_gap(L) < MOUTH_OPEN:
        return photo, False
    import cv2
    ph, pw = photo.shape[:2]
    inner = polygon_mask((ph, pw), L[LIPS_INNER, :2], grow=0.12) > 0.5
    outer = polygon_mask((ph, pw), L[LIPS_OUTER, :2], grow=0.0) > 0.5
    ring = outer & ~inner
    if ring.sum() < 20:
        return photo, False
    out = cv2.inpaint(np.ascontiguousarray(photo), inner.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)
    lip = np.median(photo[ring], 0)
    # inpainting pulls in the teeth at the edge: mostly lip colour, a little texture
    fill = 0.75 * lip + 0.25 * out.astype(np.float32)
    # a slightly darker seam where the lips meet, soft edges to the real lips
    ys = np.arange(ph, dtype=np.float32)[:, None]
    mid = (L[13, 1] + L[14, 1]) / 2
    half = max(2.0, abs(L[14, 1] - L[13, 1]) / 2)
    fill = fill * (1 - 0.18 * np.exp(-((ys - mid) / (0.35 * half)) ** 2))[..., None]
    m = polygon_mask((ph, pw), L[LIPS_INNER, :2], grow=0.12, blur=0.004 * pw)[..., None]
    out = photo.astype(np.float32) * (1 - m) + fill * m
    return np.clip(out, 0, 255).astype(np.uint8), True


DETAIL_MIX, DETAIL_CAP, DETAIL_SIGMA = 0.8, 14.0, 1.6    # how much of the photo's own fine detail goes onto the skin


def denoise(photo, L):
    """Edge-preserving smoothing of JPEG blocks and noise (bilateral filter),
    scaled to the face size so a big photo keeps its pores."""
    import cv2
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    d = int(np.clip(fh / 120, 3, 9)) | 1
    return cv2.bilateralFilter(np.ascontiguousarray(photo), d, 18, d * 0.8)


def skin_median(photo, L):
    """Median skin colour (RGB float) at cheeks and middle forehead, taken in LAB."""
    import cv2
    ph, pw = photo.shape[:2]
    rad = max(2, int(0.02 * pw))
    lab = cv2.cvtColor(np.ascontiguousarray(photo), cv2.COLOR_RGB2LAB)
    s = np.concatenate([lab[max(0, int(L[i, 1]) - rad):int(L[i, 1]) + rad,
                            max(0, int(L[i, 0]) - rad):int(L[i, 0]) + rad].reshape(-1, 3) for i in CHEEK_POINTS])
    m = np.median(s, 0).astype(np.uint8)
    return cv2.cvtColor(m[None, None], cv2.COLOR_LAB2RGB)[0, 0].astype(np.float32)


def photo_texture(head, photo, base=None, lam=0.02, debug=None, geometry_light=False):
    """Texture (PIL RGBA, size of the head's face_bsm_alp) with the photo on it.
    head: faceforge.head.Head, photo: PIL image or uint8 array.
    base: float (H,W,4) texture to start from (default: the head's own).
    debug: dict that receives intermediate pictures and numbers."""
    photo = np.asarray(photo.convert('RGB') if isinstance(photo, Image.Image) else photo, np.uint8)[..., :3]
    ph, pw = photo.shape[:2]
    base = head.texture(SKIN_TEXTURE) if base is None else base
    if base is None:
        raise PhotoTextureError('head has no %s texture' % SKIN_TEXTURE)
    from .skintone import clean_forehead_strands
    base, strands = clean_forehead_strands(base)      # a fringe painted on a head would stay under the new face
    if debug is not None:
        debug['base_strands'] = round(strands, 4)
    th, tw = base.shape[:2]

    # ---- landmarks on head and photo
    P3, _ = head_landmarks(head)
    L = detect(photo)
    if L is None:
        raise PhotoTextureError('no face found in the photo')
    untouched = photo                       # the photo as it is: its fine detail (pores, freckles, stubble) comes back below
    photo = denoise(photo, L)
    photo, mouth_filled = close_mouth(photo, L)
    use = ~np.isnan(P3[:, 0])
    use[IRIS] = False
    use[LIPS_INNER] = False                 # the head's mouth is closed, the photo's may not be
    if use.sum() < 100:
        raise PhotoTextureError('too few landmarks on the head (%d)' % use.sum())
    Q = np.stack([L[:, 0], -L[:, 1], -L[:, 2]], 1)          # photo, y up, z towards camera

    # ---- camera: similarity, then smooth residual warp in 3D
    s, R, t = umeyama(P3[use], Q[use])
    def rigid(v):
        w = s * v @ R.T + t
        return np.stack([w[:, 0], -w[:, 1]], 1), w[:, 2]          # photo xy, depth (larger = nearer)
    proj_lm, _ = rigid(P3[use])
    resid = L[use, :2] - proj_lm
    sharp = [i for i in SHARP if use[i]]
    idx = np.nonzero(use)[0]
    lam_v = np.where(np.isin(idx, sharp), lam * 0.1, lam)
    warp = rbf_fit(P3[use], resid, lam_v)
    if debug is not None:
        debug['landmark_error_rigid_px'] = float(np.linalg.norm(resid, axis=1).mean())
        debug['scale_px_per_m'] = float(s)
        fit = proj_lm + rbf_eval(warp, P3[use])
        debug['landmark_error_warped_px'] = float(np.linalg.norm(L[use, :2] - fit, axis=1).mean())

    # ---- skin geometry
    parts = [p for p in head.parts if p.texture == SKIN_TEXTURE and p.material in SKIN_MATERIALS]
    pos, nrm, uv, faces, owner = head.stacked(parts)
    vxy, vdepth = rigid(pos)
    vxy = vxy + rbf_eval(warp, pos)
    camera_normals = nrm @ R.T
    facing = camera_normals[:, 2]
    from .skinlight import delight, eye_depth, geometry_delight
    light_fit = None
    if geometry_light:
        photo, light_fit = geometry_delight(photo, L, vxy, vdepth, camera_normals, faces)
        if debug is not None:
            debug['geometry_light_fit'] = light_fit
    photo = eye_depth(delight(photo, L, mix=0.30 if light_fit is not None else 0.65), L)

    # visibility: depth buffer of the face surfaces seen from the photo camera
    # (not the base head's hair, which the person in the photo does not have)
    apos, _, _, afaces, _ = head.stacked([head.parts[k] for k in face_parts(head)])
    axy, adepth = rigid(apos)
    _, _, zbuf = rasterize(axy[afaces], pw, ph, depth=-adepth[afaces])

    # ---- texels
    tri_id, bary, _ = rasterize(np.stack([uv[:, 0] * tw, uv[:, 1] * th], 1)[faces], tw, th)
    covered = tri_id >= 0
    t_xy = interpolate(vxy, faces, tri_id, bary)                 # warped photo position
    t_rxy = interpolate(rigid(pos)[0], faces, tri_id, bary)      # rigid photo position
    t_depth = interpolate(vdepth[:, None], faces, tri_id, bary)[..., 0]
    t_face = interpolate(facing[:, None], faces, tri_id, bary)[..., 0]

    zb = sample(np.where(np.isfinite(zbuf), -zbuf, -1e9)[..., None], t_rxy)[..., 0]
    vis = smoothstep(-0.006 * s, -0.002 * s, t_depth - zb)       # within a few mm of the front surface
    w_face = smoothstep(0.15, 0.55, t_face)
    oval = polygon_mask((ph, pw), L[FACE_OVAL, :2], grow=-0.015, blur=0.02 * pw)
    mouth = polygon_mask((ph, pw), L[LIPS_INNER, :2], grow=0.15, blur=0.006 * pw) * (0.0 if mouth_filled else 1.0)
    if mouth_filled:
        # open mouth in the photo: the lips come from the head's own closed mouth, not from the photo
        mouth = polygon_mask((ph, pw), L[LIPS_OUTER, :2], grow=0.45, blur=0.008 * pw)
    brow_row = L[BROW_POINTS, 1].max()
    forehead = forehead_skin_mask(photo, L) * (1 - photo_hair_mask(photo, pw, below=brow_row))
    w_photo = sample((oval * forehead)[..., None], t_xy)[..., 0] * (1 - sample(mouth[..., None], t_xy)[..., 0])
    # A broad smile or open mouth: the photo's smile lines, dimples and stretched lips would be
    # painted onto the neutral head.  Around the mouth the head keeps its own relaxed skin.
    from .reshape import expression_strength
    expression = expression_strength(L)
    if expression > 0.15:
        zone = polygon_mask((ph, pw), L[LIPS_OUTER, :2], grow=1.1, blur=0.03 * pw)
        # the band just above and below the lips (moustache, stubble) is real: keep the photo there
        zone = zone * (1 - polygon_mask((ph, pw), L[LIPS_OUTER, :2], grow=0.55, blur=0.012 * pw))
        w_photo = w_photo * (1 - 0.9 * expression * sample(zone[..., None], t_xy)[..., 0])
        if debug is not None:
            debug['expression_hold'] = round(expression, 2)
    inside = (t_xy[..., 0] > 0) & (t_xy[..., 0] < pw) & (t_xy[..., 1] > 0) & (t_xy[..., 1] < ph)
    w = np.where(covered & inside, vis * w_face * w_photo, 0).astype(np.float32)
    w = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255

    col = sample(photo.astype(np.float32), t_xy)
    # fine detail of the photo itself: lightness only (JPEG colour noise stays out), limited so noise cannot get loud
    import cv2
    seen = sample(untouched.astype(np.float32), t_xy)
    detail = seen - cv2.GaussianBlur(seen, (0, 0), DETAIL_SIGMA)
    detail = np.clip(detail.mean(-1, keepdims=True), -DETAIL_CAP, DETAIL_CAP)
    col = np.clip(col + detail * DETAIL_MIX, 0, 255)

    # ---- tone: the head's texture follows the photo's skin.  A gain per channel
    # (in linear light), not an offset: dark stubble and hair on the scalp stay dark
    # instead of taking on the skin difference as a tint.
    core = w > 0.8
    if core.sum() < 500:
        raise PhotoTextureError('the photo covers too little of the face')
    b_rgb = base[..., :3]

    def lin(c):
        c = np.asarray(c, np.float64) / 255.0
        return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    gain = np.clip(np.median(lin(col[core]), 0) / np.maximum(np.median(lin(b_rgb[core]), 0), 1e-4), 0.25, 2.5)
    a_lin = np.clip(lin(b_rgb) * gain, 0, 1)
    adj = np.where(a_lin > 0.0031308, 1.055 * a_lin ** (1 / 2.4) - 0.055, 12.92 * a_lin) * 255.0

    # ---- skin the photo does not show (jaw, neck, ears, forehead under hair):
    # the photo's skin tone carried outwards, with only the fine grain of the
    # base texture, so its painted beard, hairline and blank areas do not show.
    # Eyes, mouth and the scalp keep the (tone-matched) base texture.
    keep = polygon_mask((ph, pw), L[LEFT_EYE, :2], grow=0.9, blur=0.01 * pw)
    keep = np.maximum(keep, polygon_mask((ph, pw), L[RIGHT_EYE, :2], grow=0.9, blur=0.01 * pw))
    keep = np.maximum(keep, polygon_mask((ph, pw), L[LIPS_OUTER, :2], grow=0.35, blur=0.01 * pw))
    k_tex = np.where(covered & inside, sample(keep[..., None], t_xy)[..., 0], 0)
    # where the texture's alpha says "hair" (hairline, stubble mask used by the
    # hair model), the base keeps its painting: that is the hairline in the game
    hair_a = np.asarray(Image.fromarray(np.clip(base[..., 3], 0, 255).astype(np.uint8))
                        .filter(ImageFilter.GaussianBlur(max(1, tw // 256))), np.float32) / 255.0
    fill_w = np.where(covered, (1 - w) * (1 - k_tex) * (1 - hair_a), 0).astype(np.float32)
    med = skin_median(photo, L)
    tone = 0.25 * push_pull(col, (w > 0.8).astype(np.float32)) + 0.75 * med
    lum = b_rgb.astype(np.float32).mean(-1)
    blur_l = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)),
                        np.float32)
    grain = np.clip((lum + 4) / (blur_l + 4), 0.85, 1.15)
    fill = np.clip(tone * grain[..., None], 0, 255)
    adj = adj * (1 - fill_w[..., None]) + fill * fill_w[..., None]

    # the photo's own pores are smoothed away (bilateral, resampling): the base
    # texture's fine grain goes on top, so the skin does not look painted
    bl = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),
                    np.float32)
    pores = np.clip((lum + 4) / (bl + 4), 0.9, 1.1)
    col = col * (1 + (pores[..., None] - 1) * 0.6)
    out = adj * (1 - w[..., None]) + col * w[..., None]
    rgba = np.dstack([out, base[..., 3]]).astype(np.uint8)
    if debug is not None:
        debug['replaced'] = np.maximum(w, fill_w)          # texels whose base features are gone
        debug['weight'] = Image.fromarray((w * 255).astype(np.uint8))
        debug['photo_landmarks'] = L
        debug['coverage'] = float((w > 0.5).sum() / covered.sum())
        debug['mouth_filled'] = mouth_filled
    return Image.fromarray(rgba, 'RGBA')
