"""Skin colour and blending for a face texture: move the face skin towards a target tone, adjust brightness and warmth.

Only the colour of the skin region is shifted (as one smooth offset in Lab), so pores, stubble and brows stay; lips
and eyes keep their own colour because the skin mask leaves them out.  The texture's alpha channel is not touched.
The edge softness widens the fall-off of the mask, so the new tone blends into the neck, hairline and ears.
The result is written through Texture Studio's import into a copy of the face, never into the original."""
import numpy as np

from . import skintone

WORK = 256
BRIGHTNESS = (-20.0, 20.0)   # Lab L units
WARMTH = (-10.0, 10.0)       # same range as the editor's skin warmth


def seed_weights(size, ref_uv):
    """Where the typical skin colour is measured: forehead, cheeks, nose, chin, ears (never lips and eyes)."""
    return skintone.face_weights(size, ref_uv)


def _excluded(size, ref_uv):
    """Lips and the eye / brow area: they keep their own colour."""
    from .skinlight import _blob, _regions
    regions = _regions(ref_uv)
    keep = np.clip(_blob((size, size), regions['lips'][0], regions['lips'][1] * 1.7) * 1.4, 0.0, 1.0)
    for key in ('brow_r', 'brow_l'):
        u, v = ref_uv[key]
        keep = np.maximum(keep, np.clip(_blob((size, size), (u, v + 0.05), 0.045) * 1.6, 0.0, 1.0))
    return keep


def measure(rgba, seed):
    """Typical skin colour as Lab (L, a, b): median over the lit pixels of the seed mask."""
    import cv2
    rgb = np.asarray(rgba)[..., :3].astype(np.float32) / 255.0
    small = cv2.resize(rgb, (WORK, WORK), interpolation=cv2.INTER_AREA)
    w = cv2.resize(np.asarray(seed, np.float32), (WORK, WORK), interpolation=cv2.INTER_AREA)
    lab = skintone._lab(small)
    lightness = lab[..., 0]
    typical = skintone._median(lightness, w)
    lit = np.clip((lightness - 0.50 * typical) / (0.12 * typical + 1e-3), 0.0, 1.0)   # no dark stubble / brows
    inside = w * lit
    return np.array([skintone._median(lab[..., c], inside) for c in range(3)], np.float32)


def skin_weights(rgba, ref_uv, softness=0.5, median=None):
    """Soft mask (float32, texture size) of everything that is skin: pixels close to the measured skin colour, so
    face, ears and neck follow together while hair, beard, lips and eyes stay out.  `softness` 0..1 widens the
    fall-off at the edges."""
    import cv2
    rgba = np.asarray(rgba)
    h, w = rgba.shape[:2]
    if median is None:
        median = measure(rgba, seed_weights(WORK, ref_uv))
    small = cv2.resize(rgba[..., :3].astype(np.float32) / 255.0, (WORK, WORK), interpolation=cv2.INTER_AREA)
    lab = skintone._lab(small)
    light = lab[..., 0] / max(float(median[0]), 1.0)
    lit = np.clip((light - 0.55) / 0.2, 0.0, 1.0) * np.clip((1.45 - light) / 0.2, 0.0, 1.0)   # not hair, not eye whites
    chroma = np.hypot(lab[..., 1] - median[1], lab[..., 2] - median[2])
    near = np.clip((28.0 - chroma) / 12.0, 0.0, 1.0)                                    # full inside 16, none beyond 28
    mask = lit * near * (1.0 - _excluded(WORK, ref_uv))
    sigma = float(np.clip(softness, 0.0, 1.0)) * 6.0
    if sigma > 0.05:
        mask = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(mask.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC).clip(0.0, 1.0)


def rgb_to_lab(rgb):
    """Lab of one RGB colour given as 0..255 ints."""
    pixel = np.array([[rgb]], np.float32) / 255.0
    return skintone._lab(pixel)[0, 0]


def lab_to_rgb(lab):
    out = skintone._unlab(np.array([[lab]], np.float32))[0, 0]
    return tuple(int(v) for v in np.clip(out * 255.0 + 0.5, 0, 255))


def offset(current_lab, target_lab=None, match=0.0, brightness=0.0, warmth=0.0):
    """The Lab offset: `match` (0..1) of the way to the target tone plus brightness and warmth."""
    delta = np.zeros(3, np.float32)
    if target_lab is not None:
        delta += float(np.clip(match, 0.0, 1.0)) * (np.asarray(target_lab, np.float32) - np.asarray(current_lab, np.float32))
    delta[0] += float(np.clip(brightness, *BRIGHTNESS))
    warm = float(np.clip(warmth, *WARMTH))
    delta[1] += warm * 0.25
    delta[2] += warm * 0.6
    return delta


def retone(rgba, weights, delta):
    """RGBA (uint8 array or PIL image) with the Lab offset `delta` applied to the weighted skin region.
    Returns a new uint8 array; alpha is unchanged."""
    import cv2
    rgba = np.array(rgba, np.uint8)
    delta = np.asarray(delta, np.float32)
    if not np.any(np.abs(delta) > 1e-4):
        return rgba
    h, w = rgba.shape[:2]
    weights = np.asarray(weights, np.float32)
    if weights.shape != (h, w):
        weights = cv2.resize(weights, (w, h), interpolation=cv2.INTER_LINEAR)
    lab = skintone._lab(rgba[..., :3].astype(np.float32) / 255.0)
    lab = lab + weights[..., None] * delta[None, None, :]
    lab[..., 0] = np.clip(lab[..., 0], 0.0, 100.0)
    out = np.clip(skintone._unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[..., :3] = out
    return rgba
