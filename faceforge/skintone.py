"""Even out blotchy skin colour of a face texture.

Some photos carry large pale and red patches (ruddy cheeks, uneven light, flash).
On the smooth game texture they look like stains.  This keeps the pores, stubble,
brows and lips, and takes only the *large-scale* colour patches of the face skin
back towards the skin's median colour.  Small natural differences stay: a dead
zone leaves every deviation below a few Lab units untouched.
"""
import os

import numpy as np

WORK = 256            # the colour field is measured at this size
# (sigma at WORK px, dead zone L/a/b, strength L/a/b, largest step L/a/b): a coarse pass levels
# half-face patches, a fine pass the small cells that left-over spots and repairs form.
PASSES = (
    (4.0, (3.0, 2.0, 2.0), (0.70, 1.00, 1.00), (14.0, 40.0, 40.0)),
    (1.6, (4.0, 3.0, 3.0), (0.50, 0.85, 0.85), (6.0, 14.0, 14.0)),
)
SIGMA = PASSES[0][0]
RED_LIMIT = 30.0       # redder than this above the median: not treated as skin (lips, wounds)
GATE = (2.2, 4.5)      # patchiness (Lab units): even skin stays untouched, strong patches get the full effect
DARK_L = (25.0, 50.0)  # median lightness (Lab L) from which dark skin is treated: below the first value fully
DARK_GATE = 0.45       # at full dark skin the gate thresholds shrink by this share (chroma is small on dark skin)
DARK_RED = 25.0        # ... and the "too red to be skin" limit grows by this
REGIONS = (('forehead', 2.0), ('cheek_r', 2.4), ('cheek_l', 2.4), ('nose', 2.2), ('chin', 2.0),
           ('ear_r', 1.6), ('ear_l', 1.6))


def _lab(rgb):
    import cv2
    return cv2.cvtColor(np.ascontiguousarray(rgb, np.float32), cv2.COLOR_RGB2LAB)


def _unlab(lab):
    import cv2
    return cv2.cvtColor(np.ascontiguousarray(lab, np.float32), cv2.COLOR_LAB2RGB)


def _blur(x, sigma):
    import cv2
    return cv2.GaussianBlur(x, (0, 0), sigma, borderType=cv2.BORDER_REFLECT)


def face_weights(size, ref_uv):
    """Soft mask of the face skin in texture space (forehead, cheeks, nose, chin, ears)."""
    from .skinlight import _blob, _regions
    regions = _regions(ref_uv)
    mask = np.zeros((size, size), np.float32)
    for key, grow in REGIONS:
        centre, radius = regions[key]
        mask = np.maximum(mask, _blob((size, size), centre, radius * grow))
    mask = np.clip(mask * 1.6, 0.0, 1.0)
    # lips and eyes keep their own colour
    keep = np.clip(_blob((size, size), regions['lips'][0], regions['lips'][1] * 1.7) * 1.4, 0.0, 1.0)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        eye = _blob((size, size), (u, v + 0.05), 0.045)
        keep = np.maximum(keep, np.clip(eye * 1.6, 0.0, 1.0))
    return mask * (1.0 - keep)


def _median(values, weight, floor=0.5):
    picked = values[weight > floor]
    return float(np.median(picked)) if picked.size else float(np.median(values))


def blotchiness(lab, valid):
    """Spread (std) of the large-scale chroma over the skin: a measure of the patches."""
    if not (valid > 0.5).any():
        return 0.0
    low = _blur(lab * valid[..., None], SIGMA) / np.maximum(_blur(valid, SIGMA), 1e-3)[..., None]
    return float(np.sqrt(low[..., 1][valid > 0.5].var() + low[..., 2][valid > 0.5].var()))


LIGHT_SHARE = 0.0         # the evening acts on colour only: evening the lightness too took the photo's light and shadow


def even_skin_tone(texture, ref_uv, strength=1.0):
    """texture: RGBA array/image, PES face skin layout; ref_uv: reference landmark UVs.

    Returns ``(rgba uint8 array, info)``; info has ``before``/``after`` (patchiness in
    Lab units) and ``changed`` (largest colour step that was applied)."""
    import cv2
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    small = cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA)
    lab = _lab(small)
    mask = face_weights(WORK, ref_uv)

    lightness = lab[..., 0]
    typical_l = _median(lightness, mask)
    lit = np.clip((lightness - 0.50 * typical_l) / (0.12 * typical_l + 1e-3), 0.0, 1.0)   # no dark stubble / brows
    inside = mask * lit
    med = np.array([_median(lab[..., c], inside) for c in range(3)], np.float32)
    redder = np.hypot(np.maximum(lab[..., 1] - med[1], 0.0), np.maximum(lab[..., 2] - med[2], 0.0))
    paler = np.hypot(np.minimum(lab[..., 1] - med[1], 0.0), np.minimum(lab[..., 2] - med[2], 0.0))
    # pale patches are skin too; only very red spots (lips, wounds) and odd hues are left alone
    dark = float(np.clip((DARK_L[1] - typical_l) / (DARK_L[1] - DARK_L[0]), 0.0, 1.0))      # 1 = very dark skin
    skin_like = np.clip(1.0 - (redder - RED_LIMIT - DARK_RED * dark) / 12.0, 0.0, 1.0) * np.clip(1.0 - (paler - 45.0) / 15.0, 0.0, 1.0)
    valid = (inside * skin_like).astype(np.float32)

    before = blotchiness(lab, valid)
    shrink = 1.0 - DARK_GATE * dark
    gate = float(np.clip((before - GATE[0] * shrink) / ((GATE[1] - GATE[0]) * shrink), 0.0, 1.0))
    if gate <= 0.0:
        return rgba, {'before': round(before, 2), 'after': round(before, 2), 'changed': 0.0, 'gate': 0.0}
    strength = float(strength) * gate
    protect = np.clip(mask, 0.0, 1.0) * _blur(skin_like, 1.5) * _blur(lit, 1.5)
    delta = np.zeros_like(lab)
    for sigma, dead, gain, limit in PASSES:
        current = lab + delta
        weight = _blur(valid, sigma)
        low = _blur(current * valid[..., None], sigma) / np.maximum(weight, 1e-3)[..., None]
        confidence = np.clip(weight / 0.25, 0.0, 1.0)
        deviation = low - med
        excess = np.sign(deviation) * np.maximum(np.abs(deviation) - np.array(dead, np.float32), 0.0)
        step = -np.clip(excess * np.array(gain, np.float32) * strength,
                        -np.array(limit, np.float32), np.array(limit, np.float32))
        delta += step * (protect * confidence)[..., None]
    delta[..., 0] *= LIGHT_SHARE
    changed = float(np.abs(delta).max())

    corrected = lab + delta
    after = blotchiness(corrected, valid)
    info = {'before': round(before, 2), 'after': round(after, 2), 'changed': round(changed, 2), 'gate': round(gate, 2),
            'dark': round(dark, 2)}
    if changed < 0.75:                         # nothing worth touching
        return rgba, info

    field = cv2.resize(delta, (w, h), interpolation=cv2.INTER_CUBIC)
    full = _lab(rgb) + field
    out = np.clip(_unlab(full) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[..., :3] = out
    return rgba, info


# Bright patches on the brow ridge and the eyelids (flash or sheen on the photographed skin) look like orange glow
# on the smooth game texture.  Lightness above "typical skin + OVER" is brought down there; where that happened
# the colour also moves back towards the skin's own.
RING_OVER = 3.0       # Lab L units above the typical skin lightness that stay as they are
RING_KEEP = 0.1       # share of the lightness above that which is kept
RING_RADIUS = 0.085   # reach round the lid, in texture units
RING_CHROMA = 0.3     # share of the colour distance to the skin median (beyond RING_FREE) that is kept
RING_FREE = 10.0
RING_HUE = 0.9        # pull of the colour (Lab a/b) in the ring towards the skin's typical colour, lightness stays
RING_HUE_KEEP = 0.3   # share of the local colour deviation that stays on top (texture)


def calm_eye_surround(texture, ref_uv):
    """texture: RGBA array/image (PES face skin layout).  Returns ``(rgba uint8 array, info)``; info['changed'] is the
    largest lightness step (Lab L units)."""
    import cv2
    from .skinlight import _blob
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    small = _lab(cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA))
    mask = face_weights(WORK, ref_uv) > 0.5
    if mask.sum() < 200:
        return rgba, {'changed': 0.0}
    typical = float(np.median(small[..., 0][mask]))
    med = np.array([np.median(small[..., c][mask]) for c in (1, 2)], np.float32)
    ring = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        ring = np.maximum(ring, _blob((h, w), (u, v + 0.05), RING_RADIUS))
    ring = np.clip(ring * 1.5, 0.0, 1.0)
    lab = _lab(rgb)
    excess = lab[..., 0] - (typical + RING_OVER)
    new_l = np.where(excess > 0, typical + RING_OVER + RING_KEEP * excess, lab[..., 0])
    shift = (new_l - lab[..., 0]) * ring
    changed = float(-shift.min())
    if changed < 1.0:
        return rgba, {'changed': round(changed, 2)}
    vec = lab[..., 1:] - med
    size = np.hypot(vec[..., 0], vec[..., 1])
    target = np.where(size > RING_FREE, RING_FREE + RING_CHROMA * (size - RING_FREE), size)
    scale = np.where(size > 1e-3, target / np.maximum(size, 1e-3), 1.0)
    hot = (np.clip(-shift / 6.0, 0.0, 1.0))[..., None]
    lab[..., 0] = lab[..., 0] + shift
    lab[..., 1:] = lab[..., 1:] * (1 - hot) + (med + vec * scale[..., None]) * hot
    rgba[..., :3] = np.clip(_unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba, {'changed': round(changed, 2)}


def match_eye_hue(texture, ref_uv):
    """The band over the eyes stays orange against the greyer skin around it even when it is no brighter (seen in the
    game).  Pull the colour (Lab a/b) in the whole brow/lid ring towards the skin's typical colour; lightness stays.
    Run it on the finished skin texture.  Returns an RGBA uint8 array."""
    import cv2
    from .skinlight import _blob
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    small = _lab(cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA))
    mask = face_weights(WORK, ref_uv) > 0.5
    if mask.sum() < 200:
        return rgba
    med = np.array([np.median(small[..., c][mask]) for c in (1, 2)], np.float32)
    ring = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        ring = np.maximum(ring, _blob((h, w), (u, v + 0.05), RING_RADIUS))
    pull = np.clip(ring * 1.5, 0.0, 1.0)[..., None] * RING_HUE
    lab = _lab(rgb)
    lab[..., 1:] = lab[..., 1:] * (1 - pull) + (med + (lab[..., 1:] - med) * RING_HUE_KEEP) * pull
    rgba[..., :3] = np.clip(_unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba


GRAIN_TARGET = 1.5      # fine lightness spread (Lab L, std) a real skin shows; smoother skin gets grain up to it
GRAIN_SIGMAS = ((0.7, 0.65), (1.8, 0.35))   # (sigma in texture px, share of the grain): pores and finer creases


def add_skin_grain(texture, ref_uv, seed=7):
    """The smoothed game texture looks waxy.  Give the face skin the fine lightness grain of real skin (pores) up to
    GRAIN_TARGET; skin that has more fine detail than that stays as it is.  Lightness only (colour is not touched), the
    same grain for the same seed.  Returns (RGBA uint8 array, grain std that was added)."""
    import cv2
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    weight = cv2.resize(face_weights(WORK, ref_uv), (w, h), interpolation=cv2.INTER_LINEAR)
    if (weight > 0.5).sum() < 400:
        return rgba, 0.0
    lab = _lab(rgba[..., :3].astype(np.float32) / 255.0)
    fine = lab[..., 0] - _blur(lab[..., 0], 2.5)
    have = float(fine[weight > 0.5].std())
    need = float(np.sqrt(max(GRAIN_TARGET ** 2 - have ** 2, 0.0)))
    if need < 0.05:
        return rgba, 0.0
    rng = np.random.default_rng(seed)
    grain = np.zeros((h, w), np.float32)
    for sigma, share in GRAIN_SIGMAS:
        g = _blur(rng.standard_normal((h, w)).astype(np.float32), sigma)
        grain += share * g / max(float(g.std()), 1e-6)
    grain /= max(float(grain.std()), 1e-6)
    lab[..., 0] = np.clip(lab[..., 0] + grain * need * weight, 0.0, 100.0)
    rgba[..., :3] = np.clip(_unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba, need


BROW_GAIN = 1.8         # how much darker than the skin around the brows become (1 = as they are)
BROW_FLOOR = 10.0       # darkest lightness (Lab L) a brow reaches
BROW_RADIUS = 0.05      # texture units around each brow


def deepen_brows(texture, ref_uv, gain=BROW_GAIN):
    """The brows on the smoothed texture come out pale and patchy next to a photo's.  Inside the brow zone, every pixel
    that is darker than the skin around it is pushed further from the skin by `gain` (and its colour made a little
    greyer); skin-coloured pixels are not touched.  Returns (RGBA uint8 array, mean extra darkness in Lab L)."""
    from .skinlight import _blob
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    lab = _lab(rgba[..., :3].astype(np.float32) / 255.0)
    zone = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        zone = np.maximum(zone, _blob((h, w), (u, v + 0.02), BROW_RADIUS))
    zone = np.clip(zone * 1.5, 0.0, 1.0)
    inside = zone > 0.5
    ring = (_blur(zone, 12.0) > 0.05) & ~inside
    if inside.sum() < 100 or ring.sum() < 100:
        return rgba, 0.0
    skin_l = float(np.median(lab[..., 0][ring]))
    dark = np.clip((skin_l - 3.0 - lab[..., 0]) / 6.0, 0.0, 1.0)         # 0 for skin, 1 for clearly darker pixels
    new_l = np.maximum(skin_l - (skin_l - lab[..., 0]) * gain, BROW_FLOOR)
    weight = zone * dark
    before = lab[..., 0].copy()
    lab[..., 0] = lab[..., 0] * (1 - weight) + np.minimum(new_l, lab[..., 0]) * weight
    lab[..., 1:] *= (1 - 0.25 * weight)[..., None]
    rgba[..., :3] = np.clip(_unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba, float((before - lab[..., 0])[inside].mean())


GLOSS_JUMP = 25.0       # temple / hairline gloss that differs from the face by more than this (0..255) is levelled


def level_gloss(srm, ref_uv):
    """Some base heads carry a gloss map (face_srm) whose forehead edge and temples differ strongly from the face; in
    the game that shows as a bright or pale strip along the temple.  When the difference is large, the whole map gets
    the typical value of the face skin (flat gloss, seen without the strip in the game); otherwise it stays.
    srm: float array (H, W, 4).  Returns (array, True when it was levelled)."""
    import cv2
    a = np.asarray(srm, np.float32)
    h, w = a.shape[:2]
    mask = cv2.resize(face_weights(WORK, ref_uv), (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
    if mask.sum() < 200:
        return a, False
    flat = np.array([np.median(a[..., c][mask]) for c in range(3)], np.float32)
    zones = (a[:int(.12 * h), int(.3 * w):int(.7 * w), :3],            # upper edge of the forehead
             a[int(.12 * h):int(.35 * h), int(.08 * w):int(.26 * w), :3],   # temples
             a[int(.12 * h):int(.35 * h), int(.74 * w):int(.92 * w), :3])
    jump = max(float(np.abs(z.reshape(-1, 3).mean(0) - flat).max()) for z in zones)
    if jump <= GLOSS_JUMP:
        return a, False
    out = a.copy()
    out[..., :3] = flat
    return out, True


TONE_MAX = (9.0, 10.0)      # the most the skin colour is moved towards the photo's: lightness, colour (Lab units)


def pull_to_tone(texture, ref_uv, target_rgb, strength=0.7):
    """Move the face skin's typical colour towards `target_rgb` (the skin colour measured in the photo), by `strength`
    of the difference but at most TONE_MAX, as one even shift (pores, shading and brows stay).  Returns
    (RGBA uint8 array, (dL, dChroma) that was applied)."""
    import cv2
    rgba = np.array(texture, np.uint8)
    h, w = rgba.shape[:2]
    weight = cv2.resize(face_weights(WORK, ref_uv), (w, h), interpolation=cv2.INTER_LINEAR)
    mask = weight > 0.5
    if mask.sum() < 400 or target_rgb is None:
        return rgba, (0.0, 0.0)
    lab = _lab(rgba[..., :3].astype(np.float32) / 255.0)
    have = np.array([np.median(lab[..., c][mask]) for c in range(3)], np.float32)
    want = _lab(np.array([[np.asarray(target_rgb, np.float32) / 255.0]], np.float32))[0, 0]
    delta = (want - have) * strength
    d_l = float(np.clip(delta[0], -TONE_MAX[0], TONE_MAX[0]))
    ab = delta[1:]
    norm = float(np.hypot(*ab))
    if norm > TONE_MAX[1]:
        ab = ab * TONE_MAX[1] / norm
    lab[..., 0] = np.clip(lab[..., 0] + d_l * weight, 0.0, 100.0)
    lab[..., 1:] += ab * weight[..., None]
    rgba[..., :3] = np.clip(_unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba, (d_l, float(np.hypot(*ab)))


def smooth_skin(texture, ref_uv, strength=0.6, sigma=7.0, light=0.35):
    """Calm the mid-scale patches of a photographed skin (posterised or harshly lit photos): the colour (a, b) of the
    face skin is pulled towards its local average, and light/dark outliers of the lightness a little towards theirs.
    Fine detail (pores, stubble edges) and the overall tone stay; lips, brows and dark stubble are left alone.
    strength 0 = off, 1 = full.  Returns an RGBA uint8 array."""
    import cv2
    rgba = np.array(texture, np.uint8)
    strength = float(np.clip(strength, 0.0, 1.0))
    if strength <= 0.0:
        return rgba
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    small = cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA)
    lab = _lab(small)
    mask = face_weights(WORK, ref_uv)
    typical_l = _median(lab[..., 0], mask)
    dark = float(np.clip((DARK_L[1] - typical_l) / (DARK_L[1] - DARK_L[0]), 0.0, 1.0))        # 1 = very dark skin
    floor = 0.50 - 0.20 * dark                      # dark skin: shadows are skin, only the very dark is brow / stubble
    lit = np.clip((lab[..., 0] - floor * typical_l) / (0.12 * typical_l + 1e-3), 0.0, 1.0)
    med = np.array([_median(lab[..., c], mask * lit) for c in range(3)], np.float32)
    redder = np.hypot(np.maximum(lab[..., 1] - med[1], 0.0), np.maximum(lab[..., 2] - med[2], 0.0))
    skin_like = np.clip(1.0 - (redder - 35.0 - 25.0 * dark) / 12.0, 0.0, 1.0)                    # not lips
    valid = (mask * lit * skin_like).astype(np.float32)
    weight = _blur(valid, sigma)
    low = _blur(lab * valid[..., None], sigma) / np.maximum(weight, 1e-3)[..., None]
    confidence = np.clip(weight / 0.25, 0.0, 1.0)
    protect = np.clip(mask, 0.0, 1.0) * _blur(skin_like, 1.5) * _blur(lit, 1.5) * confidence
    gain = np.array([light, 1.0, 1.0], np.float32)
    delta = (low - lab) * gain * strength * protect[..., None]
    field = cv2.resize(delta, (w, h), interpolation=cv2.INTER_CUBIC)
    out = np.clip(_unlab(_lab(rgb) + field) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[..., :3] = out
    return rgba


EYE_DETAIL_KEEP = 0.35    # share of the ring's own fine lightness detail that stays (lid creases)
EYE_GAP = (0.075, 0.03, 0.075)   # half width, half height, drop below the brow point (texture units)
EYE_REACH = 0.95          # ring radius as a multiple of RING_RADIUS


def calm_eye_rings(texture, ref_uv, strength=1.0):
    """Dark red rings / streaks round the eyes (harsh or posterised photos): inside the brow/lid ring the skin colour
    is replaced by the colour of the skin just outside it (normalised blur), soft edge; the fine lightness detail
    partly stays and very dark pixels (lashes, brow hair) are protected.  Returns ``(rgba uint8 array, info)``."""
    import cv2
    from .skinlight import _blob
    rgba = np.array(texture, np.uint8)
    strength = float(np.clip(strength, 0.0, 1.0))
    h, w = rgba.shape[:2]
    if strength <= 0.0:
        return rgba, {'changed': 0.0}
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    lab = _lab(rgb)
    skin = cv2.resize(face_weights(WORK, ref_uv), (w, h), interpolation=cv2.INTER_LINEAR)
    if (skin > 0.5).sum() < 400:
        return rgba, {'changed': 0.0}
    typical = float(np.median(lab[..., 0][skin > 0.5]))
    ring = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        ring = np.maximum(ring, _blob((h, w), (u, v + 0.05), RING_RADIUS * EYE_REACH))
    ring = np.clip(ring * 1.5, 0.0, 1.0)
    # the colour of the skin around the ring, carried into it (inpainting at working size, then smoothed)
    small8 = (cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA) * 255.0 + 0.5).astype(np.uint8)
    small_l = _lab(small8.astype(np.float32) / 255.0)[..., 0]
    skin_small = cv2.resize(skin, (WORK, WORK), interpolation=cv2.INTER_AREA)
    # sources must be plain lit skin: not the ring itself, not outside the face, not hairline / brow shadow
    hole = ((cv2.resize(ring, (WORK, WORK), interpolation=cv2.INTER_AREA) > 0.2) | (skin_small < 0.5)
            | (small_l < 0.8 * typical)).astype(np.uint8) * 255
    hole = cv2.dilate(hole, np.ones((3, 3), np.uint8))
    filled = cv2.inpaint(small8, hole, 7, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    filled = cv2.GaussianBlur(filled, (0, 0), 3.0)
    fill = _lab(cv2.resize(filled, (w, h), interpolation=cv2.INTER_CUBIC))
    detail = lab[..., 0] - _blur(lab[..., 0], 3.0 * w / 1024.0)
    target = fill.copy()
    target[..., 0] = fill[..., 0] + EYE_DETAIL_KEEP * detail
    dark = np.clip((0.45 * typical - lab[..., 0]) / (0.10 * typical + 1e-3), 0.0, 1.0)      # lashes, pupil, iris
    # the lid gap (eyeball, lashes) is left exactly as it is: an ellipse round each eye opening, soft edge
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / np.array([h, w], np.float32)[:, None, None]
    gap = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        d = np.hypot((xx - u) / EYE_GAP[0], (yy - (v + EYE_GAP[2])) / EYE_GAP[1])
        gap = np.maximum(gap, np.clip((1.35 - d) / 0.35, 0.0, 1.0))
    weight = (ring * strength * (1.0 - dark) * (1.0 - gap))[..., None]
    out = lab * (1 - weight) + target * weight
    changed = float(np.abs(out - lab)[..., 0].max())
    rgba[..., :3] = np.clip(_unlab(out) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba, {'changed': round(changed, 2)}


BROW_BOX = (0.09, 0.042, 0.033)   # half width, half height, drop below the brow point (texture units)


def soften_brows(texture, ref_uv, strength=0.5):
    """Brows projected from a photo (or drawn by the base head) are often too dark and heavy: inside a box round each
    brow the dark pixels are lifted towards the skin lightness and colour by `strength` (0 = off, 1 = brows nearly
    gone).  Lashes below the lid line and the eye are outside the box.  Returns an RGBA uint8 array."""
    import cv2
    rgba = np.array(texture, np.uint8)
    strength = float(np.clip(strength, 0.0, 1.0))
    if strength <= 0.0:
        return rgba
    h, w = rgba.shape[:2]
    weights = cv2.resize(face_weights(WORK, ref_uv), (w, h))
    lab = _lab(rgba[..., :3].astype(np.float32) / 255.0)
    skin = weights > 0.5
    if skin.sum() < 400:
        return rgba
    typical = float(np.median(lab[..., 0][skin]))
    med = np.array([np.median(lab[..., c][skin]) for c in (1, 2)], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    box = np.zeros((h, w), np.float32)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        d = np.hypot((xx / w - u) / BROW_BOX[0], (yy / h - (v + BROW_BOX[2])) / BROW_BOX[1])
        box = np.maximum(box, np.clip((1.15 - d) / 0.25, 0.0, 1.0))
    dark = np.clip((typical - lab[..., 0]) / (0.55 * typical + 1e-3), 0.0, 1.0)
    weight = (box * dark * strength * 0.85)[..., None]
    target = np.concatenate([np.full_like(lab[..., :1], typical * 0.92), np.broadcast_to(med, lab[..., 1:].shape)], -1)
    out = lab * (1 - weight) + target * weight
    rgba[..., :3] = np.clip(_unlab(out) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba

# forehead of the common PES skin layout (u0, u1, v0, v1): above the brows, between the temples
FOREHEAD_UV = (0.34, 0.68, 0.170, 0.288)
STRAND_LIMIT = 0.015        # share of clearly dark thin lines above which a forehead has painted hair on it


def clean_forehead_strands(tex):
    """Remove hair strands painted on the forehead of a skin texture (float (H, W, 4)).  A base head with a fringe
    keeps it as dark thin lines under every new face.  Untouched unless the lines are clearly there.
    Returns (texture, share of the forehead that was strand)."""
    import cv2
    h, w = tex.shape[:2]
    u0, u1, v0, v1 = FOREHEAD_UV
    x0, x1, y0, y1 = int(u0 * w), int(u1 * w), int(v0 * h), int(v1 * h)
    box = np.clip(tex[y0:y1, x0:x1, :3], 0, 255).astype(np.uint8)
    size = 2 * (w // 150) + 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    lines = cv2.morphologyEx(cv2.cvtColor(box, cv2.COLOR_RGB2GRAY), cv2.MORPH_BLACKHAT, kernel)
    share = float((lines > 18).mean())
    if share <= STRAND_LIMIT:
        return tex, share
    mask = cv2.dilate((lines > 12).astype(np.uint8) * 255, kernel, iterations=1)
    across = cv2.getStructuringElement(cv2.MORPH_RECT, (2 * (w // 80) + 1, 1))   # the strands run downwards:
    filled = cv2.morphologyEx(box, cv2.MORPH_CLOSE, across)                      # fill from left and right
    filled = cv2.GaussianBlur(filled, (5, 5), 0)
    soft = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (size, size), 0)
    edge = max(2, w // 128)                                       # fade out at the border of the box
    bh, bw = soft.shape
    ramp_y = np.minimum(np.arange(bh), np.arange(bh)[::-1]).astype(np.float32)
    ramp_x = np.minimum(np.arange(bw), np.arange(bw)[::-1]).astype(np.float32)
    soft = (soft * np.clip(np.minimum(ramp_y[:, None], ramp_x[None, :]) / edge, 0, 1))[..., None]
    out = tex.copy()
    out[y0:y1, x0:x1, :3] = tex[y0:y1, x0:x1, :3] * (1 - soft) + filled.astype(np.float32) * soft
    return out, share
