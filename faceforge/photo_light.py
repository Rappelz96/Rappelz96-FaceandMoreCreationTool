"""Repair clearly wrong exposure and colour casts of a photo before colours are read from it.

A normally lit photo comes back unchanged (same object).  Skin brightness is never used to judge exposure: dark
skin is not an underexposed photo.  The judge is the brightest content of the picture and the whites of the eyes."""
import numpy as np

from .imageprep import EYE_CONTOURS
from .landmarks import FACE_OVAL
from .measures import CHEEKS

SIDE_LIMIT = 1.6           # same limit as the photo check's "hard shadow"
TOP_OF_FACE, CHIN = 10, 152

def _lin(v):
    v = np.asarray(v, np.float64) / 255.0
    return np.where(v > 0.04045, ((v + 0.055) / 1.055) ** 2.4, v / 12.92)


def _srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return 255.0 * np.where(v > 0.0031308, 1.055 * v ** (1 / 2.4) - 0.055, 12.92 * v)


def _sclera(rgb, landmarks):
    """Pixels of the eye whites: the brighter, less saturated part inside both eye outlines."""
    import cv2
    if landmarks is None:
        return None
    mask = np.zeros(rgb.shape[:2], np.uint8)
    for contour in EYE_CONTOURS:
        cv2.fillPoly(mask, [np.rint(landmarks[contour, :2]).astype(np.int32)], 255)
    px = rgb[mask > 0].astype(np.float64)
    if len(px) < 40:
        return None
    luma = px @ [0.299, 0.587, 0.114]
    sat = (px.max(1) - px.min(1)) / np.maximum(px.max(1), 1)
    keep = (luma >= np.percentile(luma, 55)) & (luma <= np.percentile(luma, 96)) & (sat <= np.percentile(sat, 60))
    return None if keep.sum() < 15 else np.median(px[keep], axis=0)


def analyse(rgb, landmarks=None):
    """{'ev': exposure change in stops, 'gains': linear RGB gains of the cast correction}."""
    rgb = np.asarray(rgb, np.uint8)[..., :3]
    step = max(1, int(np.sqrt(rgb.shape[0] * rgb.shape[1] / 250000)))
    small = rgb[::step, ::step].reshape(-1, 3).astype(np.float64)
    top = float(np.percentile(small.max(1), 99))
    sclera = _sclera(rgb, landmarks)
    gain = 1.0
    if top < 200 and (sclera is None or sclera.max() < 165):
        gain = min(float(_lin(232) / max(_lin(top), 1e-4)), 4.0)
    elif landmarks is not None:
        y0, y1 = int(max(0, landmarks[TOP_OF_FACE, 1])), int(landmarks[CHIN, 1])
        x0, x1 = int(max(0, landmarks[234, 0])), int(landmarks[454, 0])
        face = rgb[y0:y1, x0:x1].reshape(-1, 3).astype(np.float64) @ [0.299, 0.587, 0.114]
        if face.size and np.median(face) > 205:
            gain = max(float(_lin(185) / _lin(np.median(face))), 0.6)

    gains = np.ones(3)
    if sclera is not None:
        eye = _lin(sclera)
        eye = eye / max(eye.mean(), 1e-6)
        lin = _lin(small[(small.max(1) < 250) & (small.max(1) > 20)])
        if len(lin) > 100:
            grey = np.mean(lin ** 6, axis=0) ** (1 / 6)              # shades of grey illuminant
            grey = grey / max(grey.mean(), 1e-6)
            # red minus blue (warm/cold), in log space; eye whites are naturally a little warm
            a = float(np.log(eye[0] / max(eye[2], 1e-6))) - 0.12
            b = float(np.log(grey[0] / max(grey[2], 1e-6)))
            if a * b > 0 and abs(a) > 0.35 and abs(b) > 0.2 and float(np.mean(small[:, 1] >= 254)) <= 0.02:
                shift = np.sign(a) * min(abs(a), abs(b), 0.6) * 0.85
                gains = np.array([np.exp(-shift / 2), 1.0, np.exp(shift / 2)])
    return {'ev': round(float(np.log2(gain)), 2), 'gains': [round(float(g), 3) for g in gains]}


def _cheek(rgb, landmarks, triple):
    """Median linear luminance of a disc in a cheek; None when it lies outside the picture."""
    centre = landmarks[list(triple), :2].mean(0)
    radius = max(3.0, 0.04 * float(np.linalg.norm(landmarks[10, :2] - landmarks[152, :2])))
    h, w = rgb.shape[:2]
    y, x = np.ogrid[:h, :w]
    px = rgb[(x - centre[0]) ** 2 + (y - centre[1]) ** 2 <= radius ** 2]
    return None if len(px) < 20 else float(np.median(_lin(px) @ [0.2126, 0.7152, 0.0722]))


def _person(rgb, landmarks, face):
    """Soft mask of the person (hair and skin); the background keeps its light.  Face outline without the model."""
    import cv2
    try:
        from .hairmatch import _segment
        mask = (_segment(rgb) > 0).astype(np.float32)
    except Exception:                                   # noqa: BLE001 - segmentation model missing
        mask = np.zeros(rgb.shape[:2], np.float32)
        cv2.fillPoly(mask, [np.rint(landmarks[FACE_OVAL, :2]).astype(np.int32)], 1.0)
    return cv2.GaussianBlur(mask, (0, 0), max(0.7, 0.012 * face))


def even_shadow(rgb, landmarks, strength=0.7):
    """Lift the shaded half of a face with a hard side shadow.  (rgb, stops lifted); rgb itself when there is none."""
    import cv2
    if landmarks is None:
        return rgb, 0.0
    right, left = (_cheek(rgb, landmarks, t) for t in CHEEKS)
    if right is None or left is None:
        return rgb, 0.0
    ratio = (max(right, left) + 1e-4) / (min(right, left) + 1e-4)
    if float(_srgb(max(right, left)) / max(_srgb(min(right, left)), 1.0)) <= SIDE_LIMIT:
        return rgb, 0.0
    gain = min(ratio, 3.0) ** strength
    h, w = rgb.shape[:2]
    face = float(np.linalg.norm(landmarks[234, :2] - landmarks[454, :2]))
    across = landmarks[454, :2] - landmarks[234, :2]
    across = across / max(face, 1.0)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = ((x - landmarks[1, 0]) * across[0] + (y - landmarks[1, 1]) * across[1]) / max(face, 1.0)
    dark = u if left < right else -u                               # positive towards the shaded side
    ramp = np.clip(dark / 0.4 + 0.5, 0.0, 1.0)
    ramp = ramp * ramp * (3 - 2 * ramp)
    lin = _lin(rgb[..., :3]).astype(np.float32)
    # only what is darker than the lit side is lifted, so highlights never blow out
    bright = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lit = max(right, left)
    room = np.clip((1.3 * lit - bright) / (0.7 * lit + 1e-4), 0.0, 1.0)
    field = (1.0 + (gain - 1.0) * ramp * room * _person(rgb, landmarks, face))[..., None].astype(np.float32)
    lin = lin * field
    knee = 0.75
    lifted = np.where(lin > knee, knee + (1 - knee) * np.tanh((lin - knee) / (1 - knee)), lin)
    out = np.where(field > 1.001, np.rint(_srgb(lifted)), rgb[..., :3]).astype(np.uint8)
    return out, round(float(np.log2(gain)), 2)


def correct(rgb, landmarks=None):
    """(rgb uint8, info).  info['changed'] is False and rgb is the input when nothing is clearly wrong."""
    info = analyse(rgb, landmarks)
    info['changed'] = abs(info['ev']) >= 0.25 or info['gains'] != [1.0, 1.0, 1.0]
    source = np.asarray(rgb, np.uint8)[..., :3]
    out, info['shadow'] = even_shadow(source, landmarks)
    if not info['changed']:
        info['changed'] = info['shadow'] > 0
        return (out if info['changed'] else rgb), info
    rgb = out
    gain = 2.0 ** info['ev'] if abs(info['ev']) >= 0.25 else 1.0
    out = np.empty_like(np.asarray(rgb, np.uint8)[..., :3])
    for c in range(3):
        x = _lin(np.arange(256)) * info['gains'][c] * gain
        if gain > 1.0:                                  # soft shoulder: brightening must not clip highlights
            knee = 0.75
            x = np.where(x > knee, knee + (1 - knee) * np.tanh((x - knee) / (1 - knee)), x)
        out[..., c] = np.rint(_srgb(x)).astype(np.uint8)[np.asarray(rgb, np.uint8)[..., c]]
    return out, info


def describe(info):
    """Short German log line of what was corrected."""
    parts = []
    if abs(info['ev']) >= 0.25:
        parts.append(f"Belichtung {info['ev']:+.1f} EV")
    if info['gains'] != [1.0, 1.0, 1.0]:
        parts.append('Farbstich ' + ('warm' if info['gains'][0] < 1 else 'kalt') + ' ausgeglichen')
    if info.get('shadow'):
        parts.append('Seitenschatten aufgehellt')
    return ', '.join(parts)
