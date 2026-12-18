"""Light and skin: the photo's lighting taken out before it goes onto the
texture, and a little of what a skin shader would add.

delight      LAB-retinex: the broad light of the photo (L channel, heavily
             smoothed inside the face) is taken out at 65 %, flash highlights
             are toned down, and a left/right brightness difference is evened
             out.  Pores and features (fine detail) stay.
eye_depth    soft shadow under the upper lid and in the inner eye corners.
blood        a faint warm, reddish tint on cheeks, nose tip, lips and ears
             (texture space), like blood under thin skin.
srm_gloss    face_srm: green channel (roughness: low on the lips, high on the
             scalp of the game's heads) lowered on forehead, nose and lips,
             raised on cheeks, chin and hairline.
"""
import numpy as np
from PIL import Image, ImageFilter

from .landmarks import FACE_OVAL, LEFT_EYE, RIGHT_EYE

UPPER_LID_R = [246, 161, 160, 159, 158, 157, 173]
UPPER_LID_L = [466, 388, 387, 386, 385, 384, 398]
INNER_CORNERS = [133, 362]


def _blur(a, r):
    import cv2
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), max(float(r), 0.3))


def _oval_mask(shape, L, blur):
    from PIL import ImageDraw
    h, w = shape
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in L[FACE_OVAL, :2]], fill=255)
    return _blur(np.asarray(m, np.float32) / 255.0, blur)


def delight(photo, L, mix=0.65):
    import cv2
    h, w = photo.shape[:2]
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    lab = cv2.cvtColor(np.ascontiguousarray(photo), cv2.COLOR_RGB2LAB).astype(np.float32)
    Lc = lab[..., 0]
    m = _oval_mask((h, w), L, 0.02 * fh)
    r = max(3.0, 0.10 * fh)
    # light inside the face only (normalised blur: no background bleeding in)
    illum = _blur(Lc * m, r) / np.maximum(_blur(m, r), 1e-3)
    core = m > 0.6
    if core.sum() < 200:
        return photo
    target = float(np.median(illum[core]))
    out = Lc - mix * (illum - target) * m
    # flash highlights: well above the local light, toned down by half
    res = out - _blur(out, max(2.0, 0.02 * fh))
    s = float(res[core].std()) + 1e-3
    hi = np.clip((res - 2.0 * s) / (2.0 * s), 0, 1) * m
    out = out - 0.5 * hi * (res - 2.0 * s)
    # sheen: on dark skin a highlight is greyish (bright, little colour); such
    # pixels go back towards the local skin colour, so the skin does not look chalky
    a_, b_ = lab[..., 1] - 128, lab[..., 2] - 128
    chroma = np.sqrt(a_ * a_ + b_ * b_)
    cm = float(np.median(chroma[core])) + 1e-3
    loc = _blur(out, max(2.0, 0.04 * fh))
    sheen = np.clip((out - loc - 0.5 * s) / (2.0 * s), 0, 1) * np.clip(1.5 * (cm - chroma) / cm + 0.3, 0, 1) * m
    dark = float(np.clip((140 - np.median(Lc[core])) / 60, 0, 1))      # 0 light skin .. 1 dark skin
    sheen *= 0.4 + 0.5 * dark
    out = out * (1 - sheen) + loc * sheen
    for c in (1, 2):
        lab[..., c] = lab[..., c] * (1 - sheen) + _blur(lab[..., c], max(2.0, 0.04 * fh)) * sheen
    # left/right: brightness of the two face halves evened out halfway, as a ramp
    xs = np.arange(w, dtype=np.float32)[None, :].repeat(h, 0)
    nx = float(L[1, 0])
    left, right = core & (xs < nx), core & (xs >= nx)
    if left.sum() > 50 and right.sum() > 50:
        d = float(out[right].mean() - out[left].mean())
        half = 0.5 * float(np.linalg.norm(L[234, :2] - L[454, :2]))
        ramp = np.clip((xs - nx) / max(half, 1.0), -1, 1)
        out = out - 0.5 * 0.5 * d * ramp * m
    out = out + (float(Lc[core].mean()) - float(out[core].mean())) * m
    lab[..., 0] = np.clip(out, 0, 255)
    return cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2RGB)


def _fit_diffuse(normals, luminance):
    """Fit ambient and directional light to skin, downweighting colour outliers."""
    median = float(np.median(luminance))
    if median < 0.004:
        return None
    values = luminance / median
    centre = normals.mean(axis=0)
    design = np.column_stack((np.ones(len(normals)), normals - centre))
    prior = np.diag([0, 2, 2, 2])
    weights = np.ones(len(values))
    for _ in range(5):
        A = design.T * weights
        coeff = np.linalg.solve(A @ design + prior, A @ values)
        err = values - design @ coeff
        spread = 1.4826 * np.median(np.abs(err - np.median(err)))
        weights = np.minimum(1.0, max(0.06, 1.5 * spread) / np.maximum(np.abs(err), 1e-6))

    strength = float(np.linalg.norm(coeff[1:]))
    coeff[1:] *= min(1.0, 0.8 / max(strength, 1e-6))
    prediction = design @ coeff
    base_error = float(np.median(np.abs(values - 1)))
    fit_error = float(np.median(np.abs(values - prediction)))
    spread = np.ptp(np.percentile(prediction, [10, 90]))
    improvement = (base_error - fit_error) / max(base_error, 1e-6)
    if improvement < 0.06 or spread < 0.09 or np.median(prediction) < 0.35:
        return None
    return coeff, centre, float(np.median(prediction)), float(improvement)


def geometry_delight(photo, L, xy, depth, normals, faces):
    """Estimate broad lighting from the normals projected into the front photo."""
    from .phototex import forehead_skin_mask, LIPS_OUTER, polygon_mask
    from .raster import interpolate, rasterize

    h, w = photo.shape[:2]
    oval = L[FACE_OVAL, :2]
    face_height = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    pad = max(4, int(face_height * 0.05))
    x0, y0 = np.maximum(0, np.floor(oval.min(axis=0)).astype(int) - pad)
    x1, y1 = np.minimum([w, h], np.ceil(oval.max(axis=0)).astype(int) + pad)
    if x1 <= x0 or y1 <= y0:
        return photo, None
    shift = np.array([x0, y0])
    crop = photo[y0:y1, x0:x1]
    local = L.copy()
    local[:, :2] -= shift
    shape = crop.shape[:2]
    blur = max(1.5, 0.012 * face_height)
    ids, bary, _ = rasterize((xy - shift)[faces], shape[1], shape[0], depth=-depth[faces])
    n = interpolate(normals, faces, ids, bary)
    np.nan_to_num(n, copy=False, nan=0.0, posinf=0.0, neginf=0.0)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    visible = (ids >= 0) & (n[..., 2] > 0.35)
    weight = _oval_mask(shape, local, blur) * forehead_skin_mask(crop, local)
    for indices, grow in ((LEFT_EYE, 0.75), (RIGHT_EYE, 0.75), (LIPS_OUTER, 0.5)):
        weight *= 1 - polygon_mask(shape, local[indices, :2], grow=grow, blur=blur)
    weight *= visible
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    fit_region = (yy < local[1, 1] + face_height * 0.10)
    nose_dist = np.hypot(xx - local[1, 0], yy - local[1, 1])
    fit_region = fit_region & (nose_dist > face_height * 0.085)

    rgb = crop.astype(np.float32) / 255.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lum = lin @ [0.2126, 0.7152, 0.0722]
    core = (weight > 0.88) & fit_region & (n[..., 2] > 0.55) & (lum > 0.004) & (lum < 0.92)
    if np.count_nonzero(core) < 500 or any(np.count_nonzero(core & half) < 120
                                         for half in (xx < local[1, 0], xx >= local[1, 0])):
        return photo, None
    stride = max(1, (np.count_nonzero(core) + 3999) // 4000)
    fit = _fit_diffuse(n[core][::stride], lum[core][::stride])
    if fit is None:
        return photo, None

    coeff, centre, reference, improvement = fit
    shade = (coeff[0] + (n - centre) @ coeff[1:]) / reference
    gain = np.clip(np.clip(shade, 0.50, 1.65) ** -0.75, 0.74, 1.32)
    smooth_gain = _blur((gain - 1) * weight, blur) / np.maximum(_blur(weight, blur), 1e-4)
    corrected = np.clip(lin * (1 + smooth_gain * weight)[..., None], 0, 1)
    srgb = np.where(corrected <= 0.0031308, 12.92 * corrected, 1.055 * corrected ** (1 / 2.4) - 0.055)
    result = photo.copy()
    result[y0:y1, x0:x1] = np.clip(srgb * 255 + 0.5, 0, 255).astype(np.uint8)
    return result, {'skin_samples': int(np.count_nonzero(core)), 'fit_improvement': improvement}


def eye_depth(photo, L, strength=0.12):
    from PIL import ImageDraw
    h, w = photo.shape[:2]
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    lw = max(1, int(0.008 * fh))
    for lid in (UPPER_LID_R, UPPER_LID_L):
        d.line([tuple(L[i, :2]) for i in lid], fill=255, width=lw)
    for i in INNER_CORNERS:
        x, y = L[i, :2]
        rr = 0.012 * fh
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=200)
    a = _blur(np.asarray(m, np.float32) / 255.0, 0.008 * fh)
    a = a / max(a.max(), 1e-3)
    out = photo.astype(np.float32) * (1 - strength * a)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def _blob(shape, centre, radius):
    h, w = shape
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    du, dv = u / w - centre[0], v / h - centre[1]
    return np.exp(-(du * du + dv * dv) / (2 * radius * radius))


def _regions(ref_uv):
    nose, chin = np.array(ref_uv['nose']), np.array(ref_uv['chin'])
    rgt, lft, top = np.array(ref_uv['right']), np.array(ref_uv['left']), np.array(ref_uv['top'])
    brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
    fh = chin[1] - top[1]
    return {
        'cheek_r': ((nose + rgt) / 2 + [0, 0.05 * fh], 0.055 * fh),
        'cheek_l': ((nose + lft) / 2 + [0, 0.05 * fh], 0.055 * fh),
        'nose': (nose + [0, -0.01 * fh], 0.03 * fh),
        'lips': (nose + 0.42 * (chin - nose), 0.04 * fh),
        'ear_r': (rgt + [-0.11 * fh, 0.0], 0.04 * fh),
        'ear_l': (lft + [0.11 * fh, 0.0], 0.04 * fh),
        'forehead': ((nose[0], (top[1] + brow) / 2 + 0.03 * fh), 0.09 * fh),
        'chin': (chin + [0, -0.06 * fh], 0.06 * fh),
        'brow': ((nose[0], brow), 0.04 * fh),
    }


def blood(tex, ref_uv, strength=1.0):
    """tex: float (H,W,4) -> same with warm tint on cheeks, nose tip, lips, ears."""
    h, w = tex.shape[:2]
    R = _regions(ref_uv)
    a = np.zeros((h, w), np.float32)
    for k, g in (('cheek_r', 0.8), ('cheek_l', 0.8), ('nose', 0.7), ('lips', 0.6), ('ear_r', 0.9), ('ear_l', 0.9)):
        c, r = R[k]
        a = np.maximum(a, g * _blob((h, w), c, r * 1.8))
    lum = tex[..., :3].mean(-1)
    a = np.clip(a, 0, 1) * strength * 0.10 * np.clip((lum - 40) / 140, 0.1, 1)   # at most 10 %, less on dark skin
    out = tex.copy()
    warm = out[..., :3] * np.array([1.12, 0.94, 0.90], np.float32)
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + warm * a[..., None]
    out[..., :3] = np.clip(out[..., :3], 0, 255)
    return out


def srm_gloss(srm, ref_uv):
    """srm: float (H,W,4) -> green (roughness) lower where skin shines, higher where matte."""
    h, w = srm.shape[:2]
    R = _regions(ref_uv)
    gl = np.zeros((h, w), np.float32)
    for k in ('forehead', 'nose', 'lips'):
        c, r = R[k]
        gl = np.maximum(gl, _blob((h, w), c, r * 1.3))
    mt = np.zeros((h, w), np.float32)
    for k in ('cheek_r', 'cheek_l', 'chin'):
        c, r = R[k]
        mt = np.maximum(mt, _blob((h, w), c, r * 1.3))
    # hairline: band just under the top of the face
    v = np.arange(h, dtype=np.float32)[:, None] / h
    top = ref_uv['top'][1]
    mt = np.maximum(mt, np.exp(-((v - top - 0.01) / 0.025) ** 2) * np.ones((1, w), np.float32) * 0.7)
    out = srm.copy()
    out[..., 1] = np.clip(out[..., 1] * (1 - 0.12 * gl) * (1 + 0.08 * mt * (1 - gl)), 0, 255)
    return out
